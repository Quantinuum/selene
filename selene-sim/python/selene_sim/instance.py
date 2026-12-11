import shutil
from pathlib import Path
from typing import Iterator, Literal, overload
from dataclasses import dataclass
import yaml


from selene_core import SeleneComponent, Simulator, ErrorModel, Runtime

from .backends import SimpleRuntime, IdealErrorModel
from .result_handling import TaggedResult, TaggedStreamEntry
from .event_hooks import EventHook, NoEventHook
from .result_handling import ResultStream, TCPStream, parse_shot
from .timeout import Timeout, TimeoutInput
from .process import SeleneProcess, SeleneProcessList


@dataclass
class ShotSpec:
    """
    Describes how a simulation run should progress through shot numbers.
    This can be customised to interleave multiple runs.
    """

    count: int
    offset: int = 0
    increment: int = 1

    def __contains__(self, shot: int) -> bool:
        delta = shot - self.offset
        if delta % self.increment != 0:
            return False
        return 0 <= (delta // self.increment) < self.count


yaml.SafeDumper.add_representer(
    ShotSpec,
    lambda dumper, data: dumper.represent_mapping(
        "tag:yaml.org,2002:map",
        {
            "count": data.count,
            "offset": data.offset,
            "increment": data.increment,
        },
    ),
)


@dataclass
class SeleneInstance:
    """
    Represents a selene instance, which is a wrapper around the selene executable
    generated from a user program by build.py's `build` function.
    """

    root: Path
    artifacts: Path
    runs: Path
    executable: Path
    library_search_dirs: list[Path]

    def __post_init__(self):
        """
        Setup the run directory ready for invocation.
        """
        self.artifacts.mkdir(parents=True, exist_ok=True)
        self.runs.mkdir(exist_ok=True)

    def write_manifest(self, data: dict):
        """
        Writes the build manifest corresponding to this instance
        for future reference.
        """
        with open(self.root / "selene.yaml", "w") as fh:
            yaml.safe_dump(data, fh)

    @staticmethod
    def _resolve_artifact_resource(root: Path, resource: str) -> Path:
        """Resolve a manifest artifact resource relative to its instance."""
        path = Path(resource)
        if path.is_absolute():
            return path

        resolved_root = root.resolve()
        root_relative_path = resolved_root / path
        if root_relative_path.exists():
            return root_relative_path

        max_prefix_length = min(len(resolved_root.parts), len(path.parts))
        for prefix_length in range(max_prefix_length, 0, -1):
            if resolved_root.parts[-prefix_length:] == path.parts[:prefix_length]:
                candidate = resolved_root.joinpath(*path.parts[prefix_length:])
                if candidate.exists():
                    return candidate
        return root_relative_path

    def save(
        self, destination: Path | str, *, include_runs: bool = False
    ) -> "SeleneInstance":
        """
        Save this instance to a permanent location.

        Saved instances still use the plugin libraries of the current Python
        environment via ``library_search_dirs``, so they must be loaded with
        the same Selene installation. When ``include_runs`` is true, run
        directories are copied as historical records; their configuration
        files still name the original paths. The executable must be contained
        in the instance root so it can be copied with the instance.

        Args:
            destination: The directory in which to save the instance.
            include_runs: Whether to include existing run directories.

        Returns:
            The saved instance, loaded from its new location.
        """
        self._check_health()

        manifest_path = self.root / "selene.yaml"
        if not manifest_path.is_file():
            raise FileNotFoundError(
                "Cannot save Selene instance: manifest does not exist "
                f"({manifest_path})."
            )

        destination = Path(destination)
        resolved_root = self.root.resolve()
        resolved_executable = self.executable.resolve()
        try:
            resolved_executable.relative_to(resolved_root)
        except ValueError:
            raise ValueError(
                "Cannot save a Selene instance whose executable is outside "
                f"its root directory ({self.executable})."
            ) from None
        resolved_destination = destination.resolve()
        if (
            resolved_destination == resolved_root
            or resolved_root in resolved_destination.parents
        ):
            raise ValueError(
                "Cannot save a Selene instance to its root directory or a "
                "directory inside it."
            )
        if destination.exists() and (
            not destination.is_dir() or any(destination.iterdir())
        ):
            raise FileExistsError(
                "Save destination exists and is not an empty directory "
                f"({destination})."
            )

        def ignore_runs(directory: str, names: list[str]) -> set[str]:
            if not include_runs and Path(directory).resolve() == resolved_root:
                return {"runs"}
            return set()

        destination_existed = destination.exists()

        try:
            shutil.copytree(
                self.root,
                destination,
                dirs_exist_ok=True,
                ignore=ignore_runs,
            )

            with open(destination / "selene.yaml") as fh:
                manifest = yaml.safe_load(fh)

            artifacts = manifest.get("artifacts", [])
            if isinstance(artifacts, list):
                for index, artifact in enumerate(artifacts):
                    if not isinstance(artifact, dict):
                        continue
                    resource = artifact.get("resource")
                    if not isinstance(resource, str):
                        continue

                    kind = artifact.get("kind")
                    kind_class = kind.get("class") if isinstance(kind, dict) else None
                    is_file_resource = index == len(artifacts) - 1 or (
                        isinstance(kind_class, str)
                        and (
                            kind_class.endswith("FileKind")
                            or kind_class == "SeleneExecutableKind"
                        )
                    )
                    if not is_file_resource:
                        continue

                    source_path = (
                        resolved_executable
                        if index == len(artifacts) - 1
                        else self._resolve_artifact_resource(self.root, resource)
                    )
                    try:
                        relative_path = source_path.resolve().relative_to(resolved_root)
                    except ValueError:
                        continue
                    artifact["resource"] = str(resolved_destination / relative_path)

            with open(destination / "selene.yaml", "w") as fh:
                yaml.safe_dump(manifest, fh)

            return SeleneInstance.load(destination)
        except Exception:
            # Remove what was written so that a retry to the same destination
            # is not rejected as a non-empty directory.
            if destination_existed:
                for path in destination.iterdir():
                    if path.is_dir() and not path.is_symlink():
                        shutil.rmtree(path, ignore_errors=True)
                    else:
                        path.unlink(missing_ok=True)
            else:
                shutil.rmtree(destination, ignore_errors=True)
            raise

    @classmethod
    def load(cls, path: Path | str) -> "SeleneInstance":
        """
        Load a previously built or saved Selene instance.

        Args:
            path: The root directory of the instance.

        Returns:
            The loaded instance.
        """
        root = Path(path)
        manifest_path = root / "selene.yaml"
        if not manifest_path.is_file():
            raise FileNotFoundError(
                "Cannot load Selene instance: manifest does not exist "
                f"({manifest_path})."
            )

        with open(manifest_path) as fh:
            manifest = yaml.safe_load(fh)

        if not isinstance(manifest, dict):
            raise ValueError(
                f"Cannot load Selene instance: invalid manifest ({manifest_path})."
            )

        artifacts = manifest.get("artifacts")
        if not isinstance(artifacts, list) or not artifacts:
            raise ValueError(
                "Cannot load Selene instance: manifest has no artifacts "
                f"({manifest_path})."
            )

        final_artifact = artifacts[-1]
        if not isinstance(final_artifact, dict) or not final_artifact.get("resource"):
            raise ValueError(
                "Cannot load Selene instance: final artifact has no resource "
                f"({manifest_path})."
            )

        executable = cls._resolve_artifact_resource(
            root, str(final_artifact["resource"])
        )
        library_search_dirs = [
            Path(directory) for directory in manifest.get("library_search_dirs") or []
        ]
        for directory in library_search_dirs:
            if not directory.is_dir():
                raise FileNotFoundError(
                    "Cannot load Selene instance: library search directory is not "
                    f"a directory ({directory}). A saved instance must be loaded "
                    "with the same Selene installation it was built with."
                )
        instance = cls(
            root,
            root / "artifacts",
            root / "runs",
            executable,
            library_search_dirs,
        )
        instance._check_health()
        return instance

    @staticmethod
    def _get_component_config(
        component: SeleneComponent, default_seed: int | None
    ) -> dict:
        """
        Helper method to generate a dictionary form of the configuration
        required for a selene component (e.g. runtime, error model, simulator).

        This is later written to a yaml file ready for selene loading.
        """
        full_python_name = ".".join(
            (component.__class__.__module__, component.__class__.__qualname__)
        )
        result = {
            "name": full_python_name,
            "file": component.library_file,
            "args": component.get_init_args(),
        }
        if component.random_seed is not None:
            result["seed"] = component.random_seed
        elif default_seed is not None:
            result["seed"] = default_seed
        return result

    def _create_new_run_directory(self) -> Path:
        """
        Creates and returns the run directory for the next user program
        invocation.
        """
        i = 1
        while (self.runs / f"{i:04d}").exists():
            i += 1
        run_dir = self.runs / f"{i:04d}"
        run_dir.mkdir()
        return run_dir

    def delete_files(self):
        """
        Deletes the files associated with this instance, including the
        executable, artifacts, and run directories.
        """
        shutil.rmtree(self.root)

    def delete_run_directories(self):
        """
        Deletes the run directories associated with this instance.
        This does not delete the artifacts directory or the executable.
        """
        for run_dir in self.runs.iterdir():
            if run_dir.is_dir():
                shutil.rmtree(run_dir)

    def _check_health(self):
        """
        Checks the health of the instance, ensuring that the root directory
        and executable exist. If they do not, raises a FileNotFoundError.

        If the runs directory does not exist, it is created.
        """
        if not self.root.exists():
            raise FileNotFoundError(
                f"This Selene instance's root directory does not exist ({self.root}). "
                "This is likely because the instance has been deleted. Please rebuild."
            )
        if not self.executable.exists():
            raise FileNotFoundError(
                f"This Selene instance's executable does not exist ({self.root}). "
                f"This is likely because the file has been deleted manually. Please rebuild."
            )

        if not self.runs.exists():
            print("Warning: The runs directory does not exist. Creating it again.")
            self.runs.mkdir(parents=True, exist_ok=True)

    @overload
    def run_shots(
        self,
        simulator: Simulator,
        n_qubits: int,
        n_shots: int = ...,
        error_model: ErrorModel = ...,
        runtime: Runtime = ...,
        event_hook: EventHook = ...,
        verbose: bool = ...,
        timeout: TimeoutInput = ...,
        results_logfile: Path | None = ...,
        random_seed: int | None = ...,
        shot_offset: int = ...,
        shot_increment: int = ...,
        n_processes: int = ...,
        parse_results: Literal[True] = ...,
        seed_mode: str = ...,
    ) -> Iterator[Iterator[TaggedResult]]: ...

    @overload
    def run_shots(
        self,
        simulator: Simulator,
        n_qubits: int,
        n_shots: int = ...,
        error_model: ErrorModel = ...,
        runtime: Runtime = ...,
        event_hook: EventHook = ...,
        verbose: bool = ...,
        timeout: TimeoutInput = ...,
        results_logfile: Path | None = ...,
        random_seed: int | None = ...,
        shot_offset: int = ...,
        shot_increment: int = ...,
        n_processes: int = ...,
        parse_results: Literal[False] = ...,
        seed_mode: str = ...,
    ) -> Iterator[Iterator[TaggedStreamEntry]]: ...

    @overload
    def run_shots(
        self,
        simulator: Simulator,
        n_qubits: int,
        n_shots: int = ...,
        error_model: ErrorModel = ...,
        runtime: Runtime = ...,
        event_hook: EventHook = ...,
        verbose: bool = ...,
        timeout: TimeoutInput = ...,
        results_logfile: Path | None = ...,
        random_seed: int | None = ...,
        shot_offset: int = ...,
        shot_increment: int = ...,
        n_processes: int = ...,
        parse_results: bool = ...,
        seed_mode: str = ...,
    ) -> Iterator[Iterator[TaggedResult] | Iterator[TaggedStreamEntry]]: ...

    def run_shots(
        self,
        simulator: Simulator,
        n_qubits: int,
        n_shots: int = 1,
        error_model: ErrorModel = IdealErrorModel(),
        runtime: Runtime = SimpleRuntime(),
        event_hook: EventHook = NoEventHook(),
        verbose: bool = False,
        timeout: TimeoutInput = None,
        results_logfile: Path | None = None,
        random_seed: int | None = None,
        shot_offset: int = 0,
        shot_increment: int = 1,
        n_processes: int = 1,
        parse_results: bool = True,
        seed_mode: str = "default",
    ) -> Iterator[Iterator[TaggedResult] | Iterator[TaggedStreamEntry]]:
        """
        Run the compiled program through multiple selene shots.

        Parsed shots yield TaggedResult entries. With parse_results=False,
        shots yield TaggedStreamEntry entries, retaining tags and log payloads
        for later postprocessing. Event hooks configure output in both modes,
        but only process entries in parsed mode.
        Args:
            simulator: The simulator plugin to use
            n_qubits: The maximum number of qubits to simulate
            n_shots: The number of shots to run
            error_model: The error model plugin to use (if any)
            runtime: The runtime plugin to use
            event_hook: Event hook that configures Selene to output
                        additional information to the results stream,
                        and handles the output.
            verbose: Whether to print verbose output for diagnostics
            timeout: Timeout configuration for various aspects of the
                     emulation run. If a timedelta is provided directly,
                     it is assumed to be the time limit of the overall
                     run. If None is provided, no timeout is set. If
                     a float is provided, it is assumed to be the time limit
                     in seconds of the overall run.
            results_logfile: The file to write the results to (if any)
            random_seed: The random seed to use for the simulator, error model,
                         and runtime if they have not been set explicitly. On
                         each shot, the random seed will be updated according to
                         to `seed_mode`.
            parse_results:
                Whether to interpret tags in the result stream.
                If True (default), tags will be stripped, interpreted,
                and routed according to their type, e.g:
                - ("USER:INT:example", 42) will be interpreted as
                    an output variable "example"
                - ("METRICS:INT:user_program:qalloc_count", 5) will
                    be interpreted as a metric with the name "qalloc_count"
                    in the "user_program" namespace, and given to a MetricStore
                    event hook WITHOUT yielding it as a result.
                If False, no stripping or routing will be done: everything
                in the result stream is passed directly to the result iterator,
                e.g:
                - ("USER:INT:example", 42) will be yielded as-is,
                  without interpretation.
                - ("METRICS:INT:user_program:qalloc_count", 5) will
                  also be yielded as-is, without interpretation.
                Setting to True provides the high level Selene interface, and
                using False allows for Selene to be used as an intermediate
                component for use with an external result stream handler.
            seed_mode: The mode for handling random seeds.
                       - "default" uses `random_seed` as a seed for an RNG that
                         itself generates the seeds on all shots.
                       - "legacy" increments the seed by 1 on each shot.
        """

        self._check_health()
        n_processes = max(1, n_processes)
        n_processes = min(n_processes, n_shots)

        timeout = Timeout.resolve_input(timeout)

        processes = SeleneProcessList()
        library_search_dirs = self.library_search_dirs.copy()
        for component in (simulator, error_model, runtime):
            library_search_dirs.extend(component.library_search_dirs)

        assert seed_mode in ("default", "legacy"), (
            f"Invalid seed_mode: {seed_mode}, must be one of 'default' or 'legacy'"
        )

        global_configuration = {
            "event_hooks": {flag: True for flag in event_hook.get_selene_flags()},
            "n_qubits": n_qubits,
            "simulator": self._get_component_config(simulator, random_seed),
            "error_model": self._get_component_config(error_model, random_seed),
            "runtime": self._get_component_config(runtime, random_seed),
            "seed_mode": seed_mode,
        }
        with TCPStream(
            timeout=timeout,
            logfile=results_logfile,
            shot_offset=shot_offset,
            shot_increment=shot_increment,
        ) as data_stream:
            global_configuration["output_stream"] = data_stream.get_uri()

            for i in range(n_processes):
                shot_spec = ShotSpec(
                    offset=shot_offset + i * shot_increment,
                    increment=shot_increment * n_processes,
                    count=n_shots // n_processes + (n_shots % n_processes > i),
                )
                run_directory = self._create_new_run_directory()
                artifact_directory = run_directory / "artifacts"
                artifact_directory.mkdir(parents=True, exist_ok=True)
                configuration = global_configuration | {
                    "shots": shot_spec,
                    "artifact_dir": artifact_directory,
                }
                processes.add(
                    SeleneProcess(
                        executable=self.executable,
                        library_search_dirs=library_search_dirs,
                        configuration=configuration,
                        run_directory=run_directory,
                        process_list_index=i,
                    )
                )

            processes.spawn()
            result_stream = ResultStream(data_stream)
            for i in range(n_shots):
                shot_idx = shot_offset + (i * shot_increment)
                if verbose:
                    print(f"Processing shot {shot_idx}")
                if data_stream.done:
                    raise Exception(
                        "Results stream has ended before all shots are processed"
                    )
                if parse_results:
                    event_hook.on_new_shot()
                relevant_process = processes.find(shot_idx)
                assert relevant_process is not None
                yield parse_shot(
                    stream=result_stream,
                    event_hook=event_hook,
                    full=parse_results,
                    process=relevant_process,
                )

        processes.wait(check_return_code=not result_stream.tainted)

    @overload
    def run(
        self,
        simulator: Simulator,
        n_qubits: int,
        runtime: Runtime = ...,
        error_model: ErrorModel = ...,
        event_hook: EventHook = ...,
        verbose: bool = ...,
        timeout: TimeoutInput = ...,
        results_logfile=None,
        random_seed: int | None = ...,
        shot_offset: int = ...,
        parse_results: Literal[True] = ...,
        seed_mode: str = ...,
    ) -> Iterator[TaggedResult]: ...

    @overload
    def run(
        self,
        simulator: Simulator,
        n_qubits: int,
        runtime: Runtime = ...,
        error_model: ErrorModel = ...,
        event_hook: EventHook = ...,
        verbose: bool = ...,
        timeout: TimeoutInput = ...,
        results_logfile=None,
        random_seed: int | None = ...,
        shot_offset: int = ...,
        parse_results: Literal[False] = ...,
        seed_mode: str = ...,
    ) -> Iterator[TaggedStreamEntry]: ...

    @overload
    def run(
        self,
        simulator: Simulator,
        n_qubits: int,
        runtime: Runtime = ...,
        error_model: ErrorModel = ...,
        event_hook: EventHook = ...,
        verbose: bool = ...,
        timeout: TimeoutInput = ...,
        results_logfile=None,
        random_seed: int | None = ...,
        shot_offset: int = ...,
        parse_results: bool = ...,
        seed_mode: str = ...,
    ) -> Iterator[TaggedResult] | Iterator[TaggedStreamEntry]: ...

    def run(
        self,
        simulator: Simulator,
        n_qubits: int,
        runtime: Runtime = SimpleRuntime(),
        error_model: ErrorModel = IdealErrorModel(),
        event_hook: EventHook = NoEventHook(),
        verbose: bool = False,
        timeout: TimeoutInput = None,
        results_logfile=None,
        random_seed: int | None = None,
        shot_offset: int = 0,
        parse_results: bool = True,
        seed_mode: str = "default",
    ) -> Iterator[TaggedResult | TaggedStreamEntry]:
        """
        Run the compiled program through a single selene shot.

        With parse_results=False, yields TaggedStreamEntry entries with tags
        and raw log payloads retained, as in run_shots.

        Args:
            simulator: The simulator plugin to use
            n_qubits: The maximum number of qubits to simulate
            runtime: The runtime plugin to use
            error_model: The error model plugin to use (if any)
            event_hook: Event hook that configures Selene to output
                        additional information to the results stream,
                        and handles the output.
            verbose: Whether to print verbose output for diagnostics
            timeout: The maximum time to wait for the program to complete
            results_logfile: The file to write the results to (if any)
            random_seed: The random seed to use for the simulator, error model,
                         and runtime if they have not been set explicitly
            seed_mode: The mode for handling random seeds. If "legacy", the
                       random_seed is used as-is. If "default", it first goes
                       through RNG, reproducing the behaviour of run_shots.
        """
        shot_generator = self.run_shots(
            simulator=simulator,
            runtime=runtime,
            error_model=error_model,
            n_qubits=n_qubits,
            n_shots=1,
            event_hook=event_hook,
            verbose=verbose,
            timeout=timeout,
            results_logfile=results_logfile,
            random_seed=random_seed,
            shot_offset=shot_offset,
            parse_results=parse_results,
            seed_mode=seed_mode,
        )
        # We cannot simply yield from the shot generator, as this can
        # cause lifetime issues with the run_shots generator.
        # Keep it in scope with a context manager.
        from contextlib import contextmanager

        @contextmanager
        def one_shot_context():
            shot = next(shot_generator)
            try:
                yield shot
            finally:
                try:
                    next(shot_generator)
                except StopIteration:
                    pass

        with one_shot_context() as context:
            yield from context
