from pathlib import Path

import pytest
import yaml
from selene_helios_qis_plugin import HeliosInterface
from selene_sim import Quest, SeleneInstance
from selene_sim.build import build

PROGRAM = Path(__file__).parent / "resources" / "qis" / "helios" / "add_3_11-any.ll"


def _build(*, build_dir=None):
    assert PROGRAM.is_file()
    return build(PROGRAM, build_dir=build_dir, interface=HeliosInterface())


def _run(runner):
    return list(runner.run(Quest(), n_qubits=10, random_seed=1024))


def test_save_load_round_trip(tmp_path):
    runner = _build()
    old_root = runner.root
    old_resolved_root = old_root.resolve()
    expected = _run(runner)
    assert expected

    destination = tmp_path / "saved"
    saved = runner.save(destination)
    assert saved.root == destination
    assert saved.executable.is_file()
    assert _run(saved) == expected

    saved_manifest_path = destination / "selene.yaml"
    assert saved_manifest_path.is_file()
    manifest_text = saved_manifest_path.read_text()
    assert str(old_root) not in manifest_text
    assert str(old_resolved_root) not in manifest_text
    manifest = yaml.safe_load(manifest_text)
    executable = Path(manifest["artifacts"][-1]["resource"])
    assert executable.is_file()
    assert executable.is_relative_to(destination.resolve())

    runner.delete_files()
    assert not old_root.exists()
    loaded = SeleneInstance.load(destination)
    assert loaded.executable.is_file()
    assert _run(loaded) == expected


def test_save_load_round_trip_from_relative_build_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = _build(build_dir=Path("relative-build"))
    assert not runner.root.is_absolute()
    assert not runner.executable.is_absolute()
    expected = _run(runner)

    destination = tmp_path / "saved-relative"
    saved = runner.save(destination)
    manifest = yaml.safe_load((destination / "selene.yaml").read_text())
    saved_executable = Path(manifest["artifacts"][-1]["resource"])
    assert saved_executable.is_absolute()
    assert saved_executable.is_relative_to(destination.resolve())

    runner.delete_files()
    loaded = SeleneInstance.load(destination)
    assert loaded.executable.is_file()
    assert _run(loaded) == expected


def test_save_only_relocates_file_artifact_resources(tmp_path, monkeypatch):
    root = tmp_path / "build"
    executable = root / "artifacts" / "program"
    executable.parent.mkdir(parents=True)
    executable.touch()
    (root / "runs").mkdir()
    manifest = {
        "created_by": "selene-build 0.1",
        "steps": [{"module": "example.steps", "class": "CompileStep"}],
        "artifacts": [
            {
                "resource": "inline program text",
                "kind": {"module": "example.kinds", "class": "ProgramStringKind"},
                "metadata": {},
            },
            {
                "resource": "artifacts/program",
                "kind": {
                    "module": "selene_core.build_utils.builtins.selene",
                    "class": "SeleneExecutableKind",
                },
                "metadata": {},
            },
        ],
        "library_search_dirs": [],
    }
    (root / "selene.yaml").write_text(yaml.safe_dump(manifest))

    monkeypatch.chdir(root)
    runner = SeleneInstance(
        Path("."),
        Path("artifacts"),
        Path("runs"),
        Path("artifacts/program"),
        [],
    )
    destination = tmp_path / "saved"
    runner.save(destination)

    saved_manifest = yaml.safe_load((destination / "selene.yaml").read_text())
    assert saved_manifest["created_by"] == manifest["created_by"]
    assert saved_manifest["steps"] == manifest["steps"]
    assert saved_manifest["artifacts"][0] == manifest["artifacts"][0]
    assert Path(saved_manifest["artifacts"][-1]["resource"]).is_relative_to(
        destination.resolve()
    )


def test_save_rejects_executable_outside_instance_root(tmp_path):
    root = tmp_path / "build"
    (root / "artifacts").mkdir(parents=True)
    (root / "runs").mkdir()
    executable = tmp_path / "external-program"
    executable.touch()
    (root / "selene.yaml").write_text(
        yaml.safe_dump(
            {
                "artifacts": [{"resource": str(executable)}],
                "library_search_dirs": [],
            }
        )
    )
    runner = SeleneInstance(
        root,
        root / "artifacts",
        root / "runs",
        executable,
        [],
    )

    with pytest.raises(ValueError, match="executable is outside its root directory"):
        runner.save(tmp_path / "saved")
    assert not (tmp_path / "saved").exists()


def test_save_loaded_absolute_relative_build_relocates_executable(
    tmp_path, monkeypatch
):
    root = tmp_path / "relative-build"
    executable = root / "artifacts" / "program"
    executable.parent.mkdir(parents=True)
    executable.touch()
    (root / "runs").mkdir()
    (root / "selene.yaml").write_text(
        yaml.safe_dump(
            {
                "artifacts": [{"resource": "relative-build/artifacts/program"}],
                "library_search_dirs": [],
            }
        )
    )

    monkeypatch.chdir(tmp_path)
    runner = SeleneInstance.load(root.resolve())
    destination = tmp_path / "saved"
    saved = runner.save(destination)

    assert saved.executable.is_relative_to(destination.resolve())


def test_load_absolute_relative_build_from_other_working_directory(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    runner = _build(build_dir=Path("relative-build"))
    root = runner.root.resolve()
    executable = runner.executable.resolve()
    other_directory = tmp_path / "other"
    other_directory.mkdir()

    monkeypatch.chdir(other_directory)
    loaded = SeleneInstance.load(root)

    assert loaded.executable == executable


def test_save_run_directories_and_invalid_destinations(tmp_path):
    runner = _build()
    assert _run(runner)
    original_runs = {path.name for path in runner.runs.iterdir()}
    assert original_runs

    without_runs = runner.save(tmp_path / "without-runs")
    assert without_runs.runs.is_dir()
    assert not list(without_runs.runs.iterdir())

    with_runs = runner.save(tmp_path / "with-runs", include_runs=True)
    assert with_runs.runs.is_dir()
    assert {path.name for path in with_runs.runs.iterdir()} == original_runs

    non_empty = tmp_path / "non-empty"
    non_empty.mkdir()
    (non_empty / "file").write_text("content")
    with pytest.raises(FileExistsError, match="not an empty directory"):
        runner.save(non_empty)

    with pytest.raises(ValueError, match="inside it"):
        runner.save(runner.root / "saved")


def test_load_without_manifest(tmp_path):
    with pytest.raises(FileNotFoundError, match="manifest does not exist"):
        SeleneInstance.load(tmp_path)


def test_save_without_manifest(tmp_path):
    root = tmp_path / "manual"
    executable = root / "artifacts" / "program"
    executable.parent.mkdir(parents=True)
    executable.touch()
    runner = SeleneInstance(
        root,
        root / "artifacts",
        root / "runs",
        executable,
        [],
    )

    with pytest.raises(FileNotFoundError, match="manifest does not exist"):
        runner.save(tmp_path / "saved")
    assert not (tmp_path / "saved").exists()


@pytest.mark.parametrize("destination_exists", [False, True])
def test_save_cleans_destination_after_failure(
    tmp_path, monkeypatch, destination_exists
):
    runner = _build()
    destination = tmp_path / "saved"
    if destination_exists:
        destination.mkdir()

    def fail_load(_cls, _path):
        raise RuntimeError("load failed")

    with monkeypatch.context() as patch:
        patch.setattr(SeleneInstance, "load", classmethod(fail_load))
        with pytest.raises(RuntimeError, match="load failed"):
            runner.save(destination)

    if destination_exists:
        assert destination.is_dir()
        assert not list(destination.iterdir())
    else:
        assert not destination.exists()

    saved = runner.save(destination)
    assert saved.executable.is_file()


def test_load_empty_manifest(tmp_path):
    manifest_path = tmp_path / "selene.yaml"
    manifest_path.write_text("")

    with pytest.raises(ValueError) as exc_info:
        SeleneInstance.load(tmp_path)
    assert str(manifest_path) in str(exc_info.value)


def test_load_missing_library_search_directory(tmp_path):
    executable = tmp_path / "program"
    executable.touch()
    missing_directory = tmp_path / "missing-library-directory"
    manifest_path = tmp_path / "selene.yaml"
    manifest_path.write_text(
        yaml.safe_dump(
            {
                "artifacts": [{"resource": str(executable)}],
                "library_search_dirs": [str(missing_directory)],
            }
        )
    )

    with pytest.raises(FileNotFoundError) as exc_info:
        SeleneInstance.load(tmp_path)
    message = str(exc_info.value)
    assert str(missing_directory) in message
    assert "same Selene installation it was built with" in message
