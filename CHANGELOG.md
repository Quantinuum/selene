# Changelog

## [0.3.8](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.8...selene-sim-v0.3.8) (2026-12-14)


### Features

* add trace filtering to Traces collections ([#286](https://github.com/Quantinuum/selene/issues/286)) ([f53178f](https://github.com/Quantinuum/selene/commit/f53178fa62855fdff854266cf3e83e6a8a79f561))


### Bug Fixes

* ensure floating point precision is retained for trace (de)serialization ([#279](https://github.com/Quantinuum/selene/issues/279)) ([18cf97e](https://github.com/Quantinuum/selene/commit/18cf97ea03270de7daffc07a78edceb7b633f612))

## [0.3.8](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.8...selene-sim-v0.3.8) (2026-12-11)


### Bug Fixes

* ensure floating point precision is retained for trace (de)serialization ([#279](https://github.com/Quantinuum/selene/issues/279)) ([18cf97e](https://github.com/Quantinuum/selene/commit/18cf97ea03270de7daffc07a78edceb7b633f612))

## [0.3.8](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.7...selene-sim-v0.3.8) (2026-11-13)


### ⚠ BREAKING CHANGES

* extend measurement tracing with schema 0.2.0 ([#274](https://github.com/Quantinuum/selene/issues/274))

### Features

* extend measurement tracing with schema 0.2.0 ([#274](https://github.com/Quantinuum/selene/issues/274)) ([8ed6d7c](https://github.com/Quantinuum/selene/commit/8ed6d7c10d8856d05f0caaf55fcbfcb424f11326))


### Bug Fixes

* handle BitcodeString wrapper in QIR-QIS conversion ([#273](https://github.com/Quantinuum/selene/issues/273)) ([81b9e5f](https://github.com/Quantinuum/selene/commit/81b9e5fbfa6c4c91efd5342942d4ff0c5e75bd39))


### Documentation

* document standalone formats testing ([#255](https://github.com/Quantinuum/selene/issues/255)) ([675ceb6](https://github.com/Quantinuum/selene/commit/675ceb6d110efcb659cb8009df1d4f6d68ff13f3))

## [0.3.7](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.6...selene-sim-v0.3.7) (2026-10-20)


### Bug Fixes

* bump selene-core dependency and make bumps automatic ([#263](https://github.com/Quantinuum/selene/issues/263)) ([8f349c1](https://github.com/Quantinuum/selene/commit/8f349c1ea1ae5e7f2d5054c472dd4870b853bacc))

## [0.3.6](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.5...selene-sim-v0.3.6) (2026-10-19)


### Bug Fixes

* Don't emit sentinel qubit IDs in traces upon failure ([#261](https://github.com/Quantinuum/selene/issues/261)) ([eb8133f](https://github.com/Quantinuum/selene/commit/eb8133f3764958c3a86c49b4a9af00467ee52f78))
* package json url fix ([#251](https://github.com/Quantinuum/selene/issues/251)) ([d2cf749](https://github.com/Quantinuum/selene/commit/d2cf74933b75a5e5ac4a530ed88c8b02902a57db))

## [0.3.5](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.4...selene-sim-v0.3.5) (2026-10-16)


### Features

* add get_global_state respecting qubit ordering without phase normalization ([#247](https://github.com/Quantinuum/selene/issues/247)) ([b61ac6c](https://github.com/Quantinuum/selene/commit/b61ac6c55f27e54e2986bc360482a801aeae00b8))
* add streaming trace format, use it in place of instruction logs ([#235](https://github.com/Quantinuum/selene/issues/235)) ([6f18bda](https://github.com/Quantinuum/selene/commit/6f18bda40783c72c988b0764f3e9578045d29130))
* Add versioned, cross-language Selene API models ([#212](https://github.com/Quantinuum/selene/issues/212)) ([df33c56](https://github.com/Quantinuum/selene/commit/df33c566cb5e81428c7983e15fe2b1db177c9deb))
* Bump lief to 1.0.0 ([#246](https://github.com/Quantinuum/selene/issues/246)) ([b13e042](https://github.com/Quantinuum/selene/commit/b13e042ea42540f01bb69baff7b3b922dc9464eb))


### Bug Fixes

* Pin ziglang to 0.16 to avoid link ordering issues with 0.17 ([#243](https://github.com/Quantinuum/selene/issues/243)) ([0b6c2b1](https://github.com/Quantinuum/selene/commit/0b6c2b18ac9ab0b48f53dfd02731358cdf9fbd68))

## [0.3.4](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.3...selene-sim-v0.3.4) (2026-10-02)


### Bug Fixes

* drop unused `libatomic` dependency from Linux wheels ([#232](https://github.com/Quantinuum/selene/issues/232)) ([9c567b8](https://github.com/Quantinuum/selene/commit/9c567b8cd802240f8014c54110b1b2de1e02a8ce))

## [0.3.3](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.2...selene-sim-v0.3.3) (2026-10-01)


### Features

* clean up any remaining user heap space after each shot ([#229](https://github.com/Quantinuum/selene/issues/229)) ([03c7be7](https://github.com/Quantinuum/selene/commit/03c7be79ae0005db226f1b0c923693a692a48a77))
* improved result stream writing and error handling ([#230](https://github.com/Quantinuum/selene/issues/230)) ([e50b2da](https://github.com/Quantinuum/selene/commit/e50b2dab539ce6c6257660427a264112a5be56e7))
* Make selene-sim depend on selene-core at 0.3.2 or above ([dfdcb7c](https://github.com/Quantinuum/selene/commit/dfdcb7cf7cd7a6693680d708a314cda20669319b))


### Bug Fixes

* bootstrap pinned Hugrenv tools for local builds ([#224](https://github.com/Quantinuum/selene/issues/224)) ([4fa53e0](https://github.com/Quantinuum/selene/commit/4fa53e025ded6fe959e3fb2a096cdf28d8528f8a))
* close parent handles in `SeleneProcess.spawn()` ([#225](https://github.com/Quantinuum/selene/issues/225)) ([5e7e159](https://github.com/Quantinuum/selene/commit/5e7e159ea484513aaca9aeec479b11f867d89021))

## [0.3.2](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.1...selene-sim-v0.3.2) (2026-09-09)


### Features

* resolve confusing llvmlite version resolution ([#218](https://github.com/Quantinuum/selene/issues/218)) ([eaea43d](https://github.com/Quantinuum/selene/commit/eaea43d49032ba83e05a92f4543202e1a024bc08))
* Support event hooks through the unparsed interface. ([#217](https://github.com/Quantinuum/selene/issues/217)) ([9152f82](https://github.com/Quantinuum/selene/commit/9152f82580fce6055c6bd7a921e6864a542a6c31))

## [0.3.1](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.0...selene-sim-v0.3.1) (2026-09-07)


### Features

* backtraces on panic ([#210](https://github.com/Quantinuum/selene/issues/210)) ([9f89a02](https://github.com/Quantinuum/selene/commit/9f89a02882a022fdff3b98bb0d9723574041204b))
* Modify inter-shot random_seed behaviour, provide legacy behaviour through seed_mode ([#209](https://github.com/Quantinuum/selene/issues/209)) ([d71751a](https://github.com/Quantinuum/selene/commit/d71751a81a1fc4f10bc51ea5fb64f612f5cc863b))
* Support sol ___future_measure ([#213](https://github.com/Quantinuum/selene/issues/213)) ([eb527d5](https://github.com/Quantinuum/selene/commit/eb527d5822b420ca3c8801205f82c018f8051d72))


### Dependencies

* Widen numpy, llvmlite, pyyaml, pydantic dependencies. Bump minimum ziglang and lief. ([#204](https://github.com/Quantinuum/selene/issues/204)) ([0e8aea3](https://github.com/Quantinuum/selene/commit/0e8aea3f930b33f437f744306258c4bc501f0834))

## [0.3.0](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.0-alpha.3...selene-sim-v0.3.0) (2026-07-22)


### Features

* Add dependency loader for interactive mode ([#199](https://github.com/Quantinuum/selene/issues/199)) ([1830161](https://github.com/Quantinuum/selene/commit/183016170edcada5eedf7c4cdb4e0609e377660b))


### Dependencies

* **selene-core:** bump qir-qis dependency to 0.1.10 in selene-core ([21ca271](https://github.com/Quantinuum/selene/commit/21ca2714c05445f07f0f6b87457e2083ee5812ac))

## [0.3.0-alpha.3](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.0-alpha.2...selene-sim-v0.3.0-alpha.3) (2026-07-21)


### Features

* cleanup C interfaces ([#196](https://github.com/Quantinuum/selene/issues/196)) ([d267edf](https://github.com/Quantinuum/selene/commit/d267edf217300a25063a7ef45ab985f13466c8a4))

## [0.3.0-alpha.2](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.0-alpha.1...selene-sim-v0.3.0-alpha.2) (2026-07-16)


### Features

* Sync from 0.2 updates ([#194](https://github.com/Quantinuum/selene/issues/194)) ([b3c1093](https://github.com/Quantinuum/selene/commit/b3c10937775e6ca51387d39c188c77a0fa2c18d8))

## [0.3.0-alpha.1](https://github.com/Quantinuum/selene/compare/selene-sim-v0.3.0-alpha.0...selene-sim-v0.3.0-alpha.1) (2026-06-12)


### ⚠ BREAKING CHANGES

* Use struct exports for all plugin types, separate error model and simulator ([#169](https://github.com/Quantinuum/selene/issues/169))
* Add handling for an additional gateset ([#119](https://github.com/Quantinuum/selene/issues/119))

### Features

* Add __version__ attributes ([#137](https://github.com/Quantinuum/selene/issues/137)) ([379ae01](https://github.com/Quantinuum/selene/commit/379ae0151f18c7410a5f02457a79cc86b5df9d30))
* Add event hook which records measurement results ([#104](https://github.com/Quantinuum/selene/issues/104)) ([01300ee](https://github.com/Quantinuum/selene/commit/01300ee5d4825e2dfc6500941d0540c3ff06988a)), closes [#103](https://github.com/Quantinuum/selene/issues/103)
* Add handling for an additional gateset ([#119](https://github.com/Quantinuum/selene/issues/119)) ([5180b80](https://github.com/Quantinuum/selene/commit/5180b80bd64bfddce68da4b61827d995642fc3d7))
* Add simulate_delay functionality ([#139](https://github.com/Quantinuum/selene/issues/139)) ([cca97fa](https://github.com/Quantinuum/selene/commit/cca97fa0c4cbc22185351be33508fe09713c792c))
* Add support for object files provided as bytes ([#94](https://github.com/Quantinuum/selene/issues/94)) ([c4cfac6](https://github.com/Quantinuum/selene/commit/c4cfac69d916650bb716d56bc00a1da79645faf2))
* add timing to builtin runtimes and batching options to softrz runtime ([#158](https://github.com/Quantinuum/selene/issues/158)) ([049e123](https://github.com/Quantinuum/selene/commit/049e1231ba70ced08aa6477cf9c7efb579d4f659))
* Better exception handling for parse_shots=False ([#70](https://github.com/Quantinuum/selene/issues/70)) ([3caf530](https://github.com/Quantinuum/selene/commit/3caf530dfcf616fa3f2e335692b6963a1b828b11))
* Build improvements ([#142](https://github.com/Quantinuum/selene/issues/142)) ([12f399b](https://github.com/Quantinuum/selene/commit/12f399bc1005b2bf041e9e4cbe15dc7ed1737417))
* Bump selene-core dependency and relax guppylang testing dependency ([#120](https://github.com/Quantinuum/selene/issues/120)) ([6375791](https://github.com/Quantinuum/selene/commit/6375791d047a4de2293f624e810101a50ac6a5f8))
* Cleanup error'd processes before log collection ([#98](https://github.com/Quantinuum/selene/issues/98)) ([77e698e](https://github.com/Quantinuum/selene/commit/77e698eb20bc60b6449e8655c1b655a12a8a363d))
* **compiler:** Bump tket version; add wasm + gpu to the hugr-qis registry ([c69155d](https://github.com/Quantinuum/selene/commit/c69155d9717e942c6c67065dbf47cdb156542689))
* correct shot end strategy and error processing ([#91](https://github.com/Quantinuum/selene/issues/91)) ([93eaeb0](https://github.com/Quantinuum/selene/commit/93eaeb00fe22c701a5de81afee238f31e089ea03))
* Emit a nicer error when trying to emulate unsupported pytket ops ([#72](https://github.com/Quantinuum/selene/issues/72)) ([d88a28a](https://github.com/Quantinuum/selene/commit/d88a28a827d15fb2fcbc036964452fdcfd7b1cd8))
* Fine-grained timeout configuration ([#69](https://github.com/Quantinuum/selene/issues/69)) ([072842e](https://github.com/Quantinuum/selene/commit/072842efa396ab9d964f4abd6ef4badb49bf002a))
* Interactive use of Selene from python ([#135](https://github.com/Quantinuum/selene/issues/135)) ([db3028d](https://github.com/Quantinuum/selene/commit/db3028d250746b00e4f4cb671a780b9cb888d95f))
* Make interfaces shared, add ArgReader ([#171](https://github.com/Quantinuum/selene/issues/171)) ([143e742](https://github.com/Quantinuum/selene/commit/143e742d1a5912dd8c92f44dd31a69f462ac3c88))
* QIR support using QIR-QIS ([#114](https://github.com/Quantinuum/selene/issues/114)) ([70ab294](https://github.com/Quantinuum/selene/commit/70ab294ffcabbb2cc81a29263bca60cd04f6579f))
* Quest performance improvements ([#133](https://github.com/Quantinuum/selene/issues/133)) ([af640e9](https://github.com/Quantinuum/selene/commit/af640e9999169cca3096708b76ea9fde1389b89e))
* random_advance ([#55](https://github.com/Quantinuum/selene/issues/55)) ([974b496](https://github.com/Quantinuum/selene/commit/974b496e3bc15b8ce155542d4f31e4e9fad245ed))
* Record simulated delays in event hooks ([#154](https://github.com/Quantinuum/selene/issues/154)) ([608884a](https://github.com/Quantinuum/selene/commit/608884ac1afe08ad6976cf7f9480f77034d5bd9b))
* Result stream handling refactor ([#93](https://github.com/Quantinuum/selene/issues/93)) ([607a55e](https://github.com/Quantinuum/selene/commit/607a55e6033e737bbaf5fd665f9ec04dc1348618))
* Stim improvements (more ops + state printing) ([#115](https://github.com/Quantinuum/selene/issues/115)) ([867d5e5](https://github.com/Quantinuum/selene/commit/867d5e5eba308eda3087e61690181b2030cbb56f))
* Support state-dump passthrough on quantum replay simulator ([#108](https://github.com/Quantinuum/selene/issues/108)) ([1b01a01](https://github.com/Quantinuum/selene/commit/1b01a014f836c040554c3d1fffe8b9fc9d1eb2e3))
* test on QIS instead of relying on the upper stack ([#150](https://github.com/Quantinuum/selene/issues/150)) ([b80a9c4](https://github.com/Quantinuum/selene/commit/b80a9c411e58ef4987e90fd8511088f9b617f889))
* Test on QIS snapshots ([#134](https://github.com/Quantinuum/selene/issues/134)) ([c4d58ab](https://github.com/Quantinuum/selene/commit/c4d58ab2828fe6fdc221c90022200921690d8563))
* Traces for analytics ([#160](https://github.com/Quantinuum/selene/issues/160)) ([24b9978](https://github.com/Quantinuum/selene/commit/24b997803cc91a5efc7039c91dd19509f1883e8e))
* update to tket-qsystem 0.20 ([#66](https://github.com/Quantinuum/selene/issues/66)) ([7191b07](https://github.com/Quantinuum/selene/commit/7191b07c00571c0298b3cfc334058d3e649fe377))
* Use mingw instead of msvc for windows wheels ([#143](https://github.com/Quantinuum/selene/issues/143)) ([3d91514](https://github.com/Quantinuum/selene/commit/3d91514ad96d43924c9444190aa8a4af73554722))
* Use SeleneStartupError for errors before shot_start ([#170](https://github.com/Quantinuum/selene/issues/170)) ([85c2907](https://github.com/Quantinuum/selene/commit/85c290767ec5f8dd50b8fcb7f17da8766c89cf58))
* Use struct exports for all plugin types, separate error model and simulator ([#169](https://github.com/Quantinuum/selene/issues/169)) ([c44a5c9](https://github.com/Quantinuum/selene/commit/c44a5c9e226165db1100a43fa2f57a37f4dca6fa))


### Bug Fixes

* add `___barrier` to Helios QIS for QIR emulation ([#136](https://github.com/Quantinuum/selene/issues/136)) ([dfbc4c3](https://github.com/Quantinuum/selene/commit/dfbc4c37e3533b23ae843d4a5b232786afb8b6b7))
* Add ENDING to allowed shot state on receiving meta information ([#100](https://github.com/Quantinuum/selene/issues/100)) ([fc4d673](https://github.com/Quantinuum/selene/commit/fc4d673172f907c791713f8d5b0c6cfd920b3d4e))
* Add numpy dependency back ([#127](https://github.com/Quantinuum/selene/issues/127)) ([c9a01eb](https://github.com/Quantinuum/selene/commit/c9a01ebbea8fe934119e12bc180e47b91cca6e12))
* avoid using qir_major_version string for QIR detection ([#123](https://github.com/Quantinuum/selene/issues/123)) ([deaa0dc](https://github.com/Quantinuum/selene/commit/deaa0dcee72833a0695cb3cdd82cad3c2374343e))
* classify lowered qir-qis bitcode as helios ([#157](https://github.com/Quantinuum/selene/issues/157)) ([67fca60](https://github.com/Quantinuum/selene/commit/67fca60db58dd6b04de8656cfc9dbd9d62a9d92f))
* **compiler:** error when entrypoint has arguments ([#84](https://github.com/Quantinuum/selene/issues/84)) ([604b131](https://github.com/Quantinuum/selene/commit/604b1311b96593609e699a6bb8251ad3c952ebdb))
* **compiler:** update tket-qystem to fix CZ bug ([#78](https://github.com/Quantinuum/selene/issues/78)) ([3991f11](https://github.com/Quantinuum/selene/commit/3991f11a73d8ceebf0346a8c43248fde73e1b549))
* correct post_runtime duration metric ([#74](https://github.com/Quantinuum/selene/issues/74)) ([0bef66a](https://github.com/Quantinuum/selene/commit/0bef66aeaaccbadf08ba38a735a5146382326c2a))
* make qir-qis optional and stabilize CI ([#164](https://github.com/Quantinuum/selene/issues/164)) ([e52c0b2](https://github.com/Quantinuum/selene/commit/e52c0b2b30a5f227943477857ca1f0175ae6a2d5))


### Documentation

* add repository citation guidance and metadata ([#146](https://github.com/Quantinuum/selene/issues/146)) ([880a58b](https://github.com/Quantinuum/selene/commit/880a58b0fb3c6227356e8bd9c5a6ea709213c312)), closes [#145](https://github.com/Quantinuum/selene/issues/145)
* Correct URL to guppy repository ([#121](https://github.com/Quantinuum/selene/issues/121)) ([27ded00](https://github.com/Quantinuum/selene/commit/27ded0063caa71db2a851835a6a290db8bdd085a))

## [0.2.16](https://github.com/Quantinuum/selene/compare/selene-sim-v0.2.15...selene-sim-v0.2.16) (2026-05-22)


### Features

* Make interfaces shared, add ArgReader ([#171](https://github.com/Quantinuum/selene/issues/171)) ([143e742](https://github.com/Quantinuum/selene/commit/143e742d1a5912dd8c92f44dd31a69f462ac3c88))

## [0.2.15](https://github.com/Quantinuum/selene/compare/selene-sim-v0.2.14...selene-sim-v0.2.15) (2026-04-28)


### Features

* Use SeleneStartupError for errors before shot_start ([#170](https://github.com/Quantinuum/selene/issues/170)) ([85c2907](https://github.com/Quantinuum/selene/commit/85c290767ec5f8dd50b8fcb7f17da8766c89cf58))


### Bug Fixes

* make qir-qis optional and stabilize CI ([#164](https://github.com/Quantinuum/selene/issues/164)) ([e52c0b2](https://github.com/Quantinuum/selene/commit/e52c0b2b30a5f227943477857ca1f0175ae6a2d5))

## [0.2.14](https://github.com/Quantinuum/selene/compare/selene-sim-v0.2.13...selene-sim-v0.2.14) (2026-04-21)


### Features

* add timing to builtin runtimes and batching options to softrz runtime ([#158](https://github.com/Quantinuum/selene/issues/158)) ([049e123](https://github.com/Quantinuum/selene/commit/049e1231ba70ced08aa6477cf9c7efb579d4f659))
* Record simulated delays in event hooks ([#154](https://github.com/Quantinuum/selene/issues/154)) ([608884a](https://github.com/Quantinuum/selene/commit/608884ac1afe08ad6976cf7f9480f77034d5bd9b))
* Traces for analytics ([#160](https://github.com/Quantinuum/selene/issues/160)) ([24b9978](https://github.com/Quantinuum/selene/commit/24b997803cc91a5efc7039c91dd19509f1883e8e))


### Bug Fixes

* classify lowered qir-qis bitcode as helios ([#157](https://github.com/Quantinuum/selene/issues/157)) ([67fca60](https://github.com/Quantinuum/selene/commit/67fca60db58dd6b04de8656cfc9dbd9d62a9d92f))

## [0.2.13](https://github.com/Quantinuum/selene/compare/selene-sim-v0.2.12...selene-sim-v0.2.13) (2026-04-10)


### Features

* Build improvements ([#142](https://github.com/Quantinuum/selene/issues/142)) ([12f399b](https://github.com/Quantinuum/selene/commit/12f399bc1005b2bf041e9e4cbe15dc7ed1737417))
* test on QIS instead of relying on the upper stack ([#150](https://github.com/Quantinuum/selene/issues/150)) ([b80a9c4](https://github.com/Quantinuum/selene/commit/b80a9c411e58ef4987e90fd8511088f9b617f889))
* Use mingw instead of msvc for windows wheels ([#143](https://github.com/Quantinuum/selene/issues/143)) ([3d91514](https://github.com/Quantinuum/selene/commit/3d91514ad96d43924c9444190aa8a4af73554722))


### Documentation

* add repository citation guidance and metadata ([#146](https://github.com/Quantinuum/selene/issues/146)) ([880a58b](https://github.com/Quantinuum/selene/commit/880a58b0fb3c6227356e8bd9c5a6ea709213c312)), closes [#145](https://github.com/Quantinuum/selene/issues/145)

## [0.2.12](https://github.com/Quantinuum/selene/compare/selene-sim-v0.2.11...selene-sim-v0.2.12) (2026-03-02)


### Features

* Add simulate_delay functionality ([#139](https://github.com/Quantinuum/selene/issues/139)) ([cca97fa](https://github.com/Quantinuum/selene/commit/cca97fa0c4cbc22185351be33508fe09713c792c))

## [0.2.11](https://github.com/Quantinuum/selene/compare/selene-sim-v0.2.10...selene-sim-v0.2.11) (2026-02-24)


### Features

* Add __version__ attributes ([#137](https://github.com/Quantinuum/selene/issues/137)) ([379ae01](https://github.com/Quantinuum/selene/commit/379ae0151f18c7410a5f02457a79cc86b5df9d30))
* Interactive use of Selene from python ([#135](https://github.com/Quantinuum/selene/issues/135)) ([db3028d](https://github.com/Quantinuum/selene/commit/db3028d250746b00e4f4cb671a780b9cb888d95f))
* Quest performance improvements ([#133](https://github.com/Quantinuum/selene/issues/133)) ([af640e9](https://github.com/Quantinuum/selene/commit/af640e9999169cca3096708b76ea9fde1389b89e))
* Stim improvements (more ops + state printing) ([#115](https://github.com/Quantinuum/selene/issues/115)) ([867d5e5](https://github.com/Quantinuum/selene/commit/867d5e5eba308eda3087e61690181b2030cbb56f))
* Test on QIS snapshots ([#134](https://github.com/Quantinuum/selene/issues/134)) ([c4d58ab](https://github.com/Quantinuum/selene/commit/c4d58ab2828fe6fdc221c90022200921690d8563))


### Bug Fixes

* add `___barrier` to Helios QIS for QIR emulation ([#136](https://github.com/Quantinuum/selene/issues/136)) ([dfbc4c3](https://github.com/Quantinuum/selene/commit/dfbc4c37e3533b23ae843d4a5b232786afb8b6b7))

## [0.2.10](https://github.com/Quantinuum/selene/compare/selene-sim-v0.2.9...selene-sim-v0.2.10) (2026-01-29)


### Bug Fixes

* Add numpy dependency back ([#127](https://github.com/Quantinuum/selene/issues/127)) ([c9a01eb](https://github.com/Quantinuum/selene/commit/c9a01ebbea8fe934119e12bc180e47b91cca6e12))

## [0.2.9](https://github.com/Quantinuum/selene/compare/selene-sim-v0.2.8...selene-sim-v0.2.9) (2026-01-29)


### Bug Fixes

* avoid using qir_major_version string for QIR detection ([#123](https://github.com/Quantinuum/selene/issues/123)) ([deaa0dc](https://github.com/Quantinuum/selene/commit/deaa0dcee72833a0695cb3cdd82cad3c2374343e))


### Documentation

* Correct URL to guppy repository ([#121](https://github.com/Quantinuum/selene/issues/121)) ([27ded00](https://github.com/Quantinuum/selene/commit/27ded0063caa71db2a851835a6a290db8bdd085a))

## [0.2.8](https://github.com/Quantinuum/selene/compare/selene-sim-v0.2.7...selene-sim-v0.2.8) (2026-01-27)


### Features

* Bump selene-core dependency and relax guppylang testing dependency ([#120](https://github.com/Quantinuum/selene/issues/120)) ([6375791](https://github.com/Quantinuum/selene/commit/6375791d047a4de2293f624e810101a50ac6a5f8))
* QIR support using QIR-QIS ([#114](https://github.com/Quantinuum/selene/issues/114)) ([70ab294](https://github.com/Quantinuum/selene/commit/70ab294ffcabbb2cc81a29263bca60cd04f6579f))

## [0.2.7](https://github.com/Quantinuum/selene/compare/selene-sim-v0.2.6...selene-sim-v0.2.7) (2026-01-08)


### Features

* Add event hook which records measurement results ([#104](https://github.com/Quantinuum/selene/issues/104)) ([01300ee](https://github.com/Quantinuum/selene/commit/01300ee5d4825e2dfc6500941d0540c3ff06988a)), closes [#103](https://github.com/Quantinuum/selene/issues/103)
* Support state-dump passthrough on quantum replay simulator ([#108](https://github.com/Quantinuum/selene/issues/108)) ([1b01a01](https://github.com/Quantinuum/selene/commit/1b01a014f836c040554c3d1fffe8b9fc9d1eb2e3))

## [0.2.6](https://github.com/quantinuum/selene/compare/selene-sim-v0.2.5...selene-sim-v0.2.6) (2025-11-18)


### Bug Fixes

* Add ENDING to allowed shot state on receiving meta information ([#100](https://github.com/quantinuum/selene/issues/100)) ([fc4d673](https://github.com/quantinuum/selene/commit/fc4d673172f907c791713f8d5b0c6cfd920b3d4e))

## [0.2.5](https://github.com/quantinuum/selene/compare/selene-sim-v0.2.4...selene-sim-v0.2.5) (2025-11-07)


### Features

* Add support for object files provided as bytes ([#94](https://github.com/quantinuum/selene/issues/94)) ([c4cfac6](https://github.com/quantinuum/selene/commit/c4cfac69d916650bb716d56bc00a1da79645faf2))
* Cleanup error'd processes before log collection ([#98](https://github.com/quantinuum/selene/issues/98)) ([77e698e](https://github.com/quantinuum/selene/commit/77e698eb20bc60b6449e8655c1b655a12a8a363d))
* **compiler:** Bump tket version; add wasm + gpu to the hugr-qis registry ([c69155d](https://github.com/quantinuum/selene/commit/c69155d9717e942c6c67065dbf47cdb156542689))
* correct shot end strategy and error processing ([#91](https://github.com/quantinuum/selene/issues/91)) ([93eaeb0](https://github.com/quantinuum/selene/commit/93eaeb00fe22c701a5de81afee238f31e089ea03))
* Emit a nicer error when trying to emulate unsupported pytket ops ([#72](https://github.com/quantinuum/selene/issues/72)) ([d88a28a](https://github.com/quantinuum/selene/commit/d88a28a827d15fb2fcbc036964452fdcfd7b1cd8))
* Result stream handling refactor ([#93](https://github.com/quantinuum/selene/issues/93)) ([607a55e](https://github.com/quantinuum/selene/commit/607a55e6033e737bbaf5fd665f9ec04dc1348618))


### Bug Fixes

* **compiler:** error when entrypoint has arguments ([#84](https://github.com/quantinuum/selene/issues/84)) ([604b131](https://github.com/quantinuum/selene/commit/604b1311b96593609e699a6bb8251ad3c952ebdb))
* **compiler:** update tket-qystem to fix CZ bug ([#78](https://github.com/quantinuum/selene/issues/78)) ([3991f11](https://github.com/quantinuum/selene/commit/3991f11a73d8ceebf0346a8c43248fde73e1b549))

## [0.2.4](https://github.com/quantinuum/selene/compare/selene-sim-v0.2.3...selene-sim-v0.2.4) (2025-08-28)


### Bug Fixes

* correct post_runtime duration metric ([#74](https://github.com/quantinuum/selene/issues/74)) ([0bef66a](https://github.com/quantinuum/selene/commit/0bef66aeaaccbadf08ba38a735a5146382326c2a))

## [0.2.3](https://github.com/quantinuum/selene/compare/selene-sim-v0.2.2...selene-sim-v0.2.3) (2025-08-26)


### Features

* Better exception handling for parse_shots=False ([#70](https://github.com/quantinuum/selene/issues/70)) ([3caf530](https://github.com/quantinuum/selene/commit/3caf530dfcf616fa3f2e335692b6963a1b828b11))
* Fine-grained timeout configuration ([#69](https://github.com/quantinuum/selene/issues/69)) ([072842e](https://github.com/quantinuum/selene/commit/072842efa396ab9d964f4abd6ef4badb49bf002a))
* update to tket-qsystem 0.20 ([#66](https://github.com/quantinuum/selene/issues/66)) ([7191b07](https://github.com/quantinuum/selene/commit/7191b07c00571c0298b3cfc334058d3e649fe377))

## [0.2.2](https://github.com/quantinuum/selene/compare/selene-sim-v0.2.1...selene-sim-v0.2.2) (2025-08-20)


### Features

* random_advance ([#55](https://github.com/quantinuum/selene/issues/55)) ([974b496](https://github.com/quantinuum/selene/commit/974b496e3bc15b8ce155542d4f31e4e9fad245ed))
