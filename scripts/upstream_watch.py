#!/usr/bin/env python3
"""Read-only upstream news and unqualified tuple drafts with a regenerated support matrix.

report writes JSON to stdout and a short summary to stderr: 0 = no news, 3 = news,
4 = incomplete (including partial API results). draft: 0 = created, 2 = refused.
Metadata and, with --no-github-api, checksum-verified engine archives are fetched.
No binary is executed; installers and locks are never written.
Profiles and release records are append-only; draft regenerates docs/COMPATIBILITY.md.
"""
from __future__ import annotations

import argparse
import ast
from contextlib import ExitStack
import copy
import datetime as dt
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from omp_strata.common import (CHUNK, IntegrityError, atomic_write_bytes, flag_pairs, prerelease_tag, read_json, release_version,
                               sha256_bytes, sha256_file)
from omp_strata.engine_component import Q4LITE_FORMAT, QWEN_FORMAT, archive_markers, archive_name, inspect_archive
from omp_strata import dflash2, nvfp4, profile as strata_profile
from omp_strata.install import GENERATED_CONFIG_KEYS, generated_config_keys, scrubbed_env
from omp_strata.layout import has_terminal_layout, stock_relpath
from omp_strata.ompcfg import CHAT_ROLES, CONTEXT_SAFETY_TOKENS
from omp_strata.profile import (BATCH_MTP_SINCE, CALIBRATION_DEFAULTS, CONVERSATION_CACHE_AUTO,
                                CONVERSATION_CACHE_MIN_TOKENS, DFLASH2_START_FLAGS, DRAFTING_SINCE, DRAFTING_SLOTS_SINCE,
                                ENGINE_ENV_GROUPS, ENGINE_ENV_REVIEWED_ENGINES, GPU_MODEL_ARCH,
                                KV_GROW_SINCE, KV_STREAMING_OFF_SINCE, PLE_RESIDENCY_SINCE, PROFILE_ID,
                                SM86_VERIFY_HITS_MIN_VRAM_MIB, START_PATH_REVIEW_SINCE, STOCK_START_ENV_DEFAULTS,
                                STOCK_START_POOL_ENV, STOCK_START_SINCE, UNSLOTH_RESIDENT_SETUP_ENV, Profile, engine_env_groups,
                                engine_env_group_values, engine_env_preconditions, engine_env_union, gpu_requirements, load, validate)
from omp_strata.receipts import gate_inventory, schema_errors
from scripts import realhost_gates, render_compatibility
from tests.unit.test_strata_surface import routes

ROOT = Path(__file__).resolve().parents[1]
GITHUB = "https://api.github.com"
HF = "https://huggingface.co"
REPOS = {"strata": "Niko1221/Strata", "omp": "can1357/oh-my-pi"}
CONSTANTS = ("MIN_ENGINE", "MIN_DRIVER", "CUDA_WHEELS", "PY_PACKAGES", "LLAMA_CPP_COMMIT", "HF_REVISIONS")
SHA40 = re.compile(r"[0-9a-f]{40}\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")

# Exact v0.1.39 AST branches outside this Windows, text-only lane.
# Their guards must be false; changed branches get the normal fail-closed pure_exec review.
NON_PLANNING_BRANCHES_0_1_39 = {
    "9fb87c80079cfecb09d86ad1baa5ee0c28912f18c365a2abedb4e26175dbfd19",  # Linux rotational PLE IO
    "a08debe9f17b323faa3f63f098bb63e35f7471f5b86ef9b37524acf76dcca13d",  # vision VRAM tip
    "cdaf5f8f1b9b04a523c6945e47d6f401dea5ab5496435105d7c2a3ef7e16a72a",  # vision config-file reads
}
# v0.1.39+ `setup --parallel N` (#465): this branch writes cfg["parallel"] = N and prints parallel_note, which warns when
# N exceeds stock's recommendation for the card. Skipped unless a profile asks for N; then run with its helpers.
OPT_IN_PARALLEL_0_1_39 = "6d789cd7488f160093167c544558c9d609c3a67793ff8d1218d2023fe01b05b7"
# v0.1.40.2+ helpers run as written (they loop): the batch-slot recommendation, the host recommendations setup
# prints (bench_tips), and v0.1.41's pure remote-cache argv helper. Any other loop body needs review.
REVIEWED_HELPERS_0_1_40_2 = {
    "83d3be46740af7da81d5970eaf49f18cd6a0d7af216842a559522a365e2508e4": "parallel_slot_gb",
    "bd6464642b3d20c90163b62c31bce5db6ca111e08239e45159aa2ba6c29d9d4a": "parallel_recommend",
    "052170339e9d51a2bddab62c6e20971dfcf333d26efd65dd7e97a0774c58a14e": "parallel_note",
    "86c45949c37a778c3178a4b30ff9d38e90295ab5591fe9c468f83841c7d42a46": "arg_after",
    "0e6beeb447ed6cf8769b27897cc0b4ba7bc9ec5195cb754f9b3d5a7f42d4a672": "bench_tips",
    "e80eccadcb01a1ab2ef3c5ea7f11b7a78dddc38f80b9acf361d37b9b97ba9af5": "recommend_remote_expert_opt",
}

# v0.1.40.1 hardware probes only gate advisory text at these exact AST statements.
# Admit the fixed probe values there only: changed callers (including new args/config work) must be reviewed.
FIXED_ADVISORY_PROBES_0_1_40_1 = {
    "db734fd045c027dd76ab2e3d5dc88f4edf2137a550713409b43d457e5ea20444",  # NVIDIA display tip
    "c8af7e748d5ff4796367e59127a73e674efa645c7c6a1dbd8422ccb88da68850",  # two-socket CPU tip
}

# v0.1.41's compute-mode warning only prints advice. The exact block includes a GPU loop/comprehension; its
# nvidia-smi input is fixed to Default, never probed. Changed callers or config/argv work must be reviewed.
FIXED_ADVISORY_PROBES_0_1_41 = {
    "a8e3adc24adae21c4d9d894aa2946bf91b4ac709e69ca384ca7ad137e3233c0c",
}

# Calculated from stock v0.1.42 setup.py. Only these exact GPU-selection bodies and default-choice
# statements may use sorting/comprehensions; pure_exec's general vocabulary stays unchanged.
REVIEWED_HELPERS_0_1_42 = {
    "68de8b17af7d72acb3260cdb8e70ebf4b5f23d09fc3e3abecb7606341087bab9": "gpu_rank",
    "9a78218294d52eb4c7267d50d6a02b749e1c33b0c0a3005c683c5f7d73940be8": "gpu_problem",
    "0280b65dc632a00d2b468cee8038ac5192a5e175d8a0e31f3170355c79f01b12": "together_ok",
    "fcfa532fd9740bee74e874564bb74b5bb835a035baf09ff9ad55c1d99cfc1a9d": "ram_ctx",
}
NON_PLANNING_BRANCHES_0_1_42 = {
    "7e62c49f55a04d5f8f5166816ddaa2813f3951e04c0d1355a191dc671f49912a",  # budget/UMA cache
    "c3ab07cc6573542ca2ab2c5bc8c695ed3d4b433f7b2c4647d243574e25b7aa82",  # opt-in replicas
}
DEFAULT_RECOMMENDATION_0_1_42 = "75fc9ff7085dea1e76e7117a7ecb020e0031d84269ee2ae356fe1ee53d8145fa"

# v0.1.44.1's fresh native NVIDIA GSQ-RCO lane only. New families remain unreviewed planning choices.
LITERAL_ALIASES_0_1_44 = frozenset({"NVFP4_GPTQ_REPO", "NVFP4_NVIDIA_REPO", "NVFP4_ENGINE"})
REVIEWED_HELPERS_0_1_44 = {
    "99dfd16d7a1dd0e422937d2cc39672a4dd306abd200916a2203fc7e14330f42c": "menu_families",
    "7a4b3888290f6d48182077e576268e917de118a2013c9af51f8eaec0405695f5": "recommended_size",
    "4d458b460202b78075f65ceb27c54e97915c900454684646f2438a47c33361f7": "unsloth_default_env",
}
NON_PLANNING_BRANCHES_0_1_44 = {
    "641e2ed7e15d487bc62521d721249ef69fcd0f064f0abcfbb30c8ee2a6e57c45",  # Windows has no rotational PLE probe
    "ae2070346ba43fbc5ef19da544091eae0bdc8967d80807b0c3b58ac0f960634d",  # Unsloth small-card adjustments
    "f2d7eae39c8fd58054a7ef4b0f76e532f015399e8382e41465c1be88027ee52f",  # opt-in image generation
    "3f076786963aadc1082582b2854a688a239f88eb89fe938a994649e47f79e827",  # opt-in image encoder config reads
}
DEFAULT_RECOMMENDATION_0_1_44 = "0bf50970e8ac2a274d3c383151ba4c3afc9193e03e15ee9e770a435ce9645a90"
INSTALLED_SIZE_0_1_44_1 = "4617c3c1d892d4d821704f5598fe8fe948b50cdf6c3a85ff4156cfc0a4158b70"
INSTALLED_CHOICE_0_1_44_1 = "266017f4d237909f12544749bdb6cb49c26a0159316c2562c95af6ddca35dc5c"
MODEL_ARGS_0_1_44 = "114b39b35e9831de7bbf86e245e3fa38473ad7dff3771927811e3c330e9093de"

# v0.2.1 (90767252): aliases must themselves be literal, never executable expressions.
LITERAL_ALIASES_0_2_1 = frozenset({"GYRO_ENGINE", "FP4LOCAL_ENGINE", "NVFP4_FP4LOCAL_REPO"})
# v0.2.1: pure planning arithmetic and informational defaults; no probes, IO or new model lanes.
REVIEWED_HELPERS_0_2_1 = {
    "6f6bac81a839e0ff0e636054c16f048598663333ac46726727beafa093dd6792": "recommend_pool_workers",  # cap 32
    "99150f1129d9c7158ec4b19b8490a0995f89f6cc484a2ce5cbddd7fef9f0770f": "low_ram_gpu_gb",  # MTP reserve
    "7ff4dd53d9a16b28961b91db83b5d2608957d5050c19ad8e3212fec6347c4d74": "low_ram_resident",
    "7da744402ac7c3994d19e240bdd5e281280c284701c4afa72bbb73efb00f884e": "recommended_size",
    "2b1f2cca41fcd31bef072318b43fffd7a7c06c158ec60060cfd74ac4757fedb0": "tier_pick",
    "13af7ed5d68db25191660cbde09dc0e22921275e5fab9c49f81652acea92eb73": "low_ram_vram",
    "99cd2a689047c6ef55cf67442a28387e774ca6a36d60324e702ceb94ec03fe60": "mem_have",
    # Fixed native-mode selection: CONTROL=False, _CONTROL_HOME=None, WIN=True; never ambient probes.
    "cbfc662321930eff04bd8da6f4562f709260d3b7834ce366ef0b10b357ca1b02": "home",
    "427d6d949caa5627c9004d6360996e4af17bbfdaf544c4791a3f10840ee67dab": "engine_exe",
    "a74279cda5834968e151a05a091eb45de1d3e3e5ac65f8c95ad3058f59ea81ff": "ple_ram_platform_ok",
}
# v0.2.1 unreachable IO/opt-ins: their entire guards must stay false in the native text-only fresh root.
NON_PLANNING_BRANCHES_0_2_1 = {
    "7fde91d2d79db871240a3619ad7c0c353df7daf4234eae537cf49d7410e61962",  # vision argv/advice
    "97790878814d4a015f347dd200e547f0070f54498654efd76775ccc5c3ceb22e",  # HIP tuning directory IO
    "cb66727ec1b2a04989af14de85d683415e39b4b7d0bc220da5b8cd59c9da793c",  # explicit MTP opt-in/out
    "9499c8eff6209e1c93a0a7589c89a0db3c3daba285840af46c12f79a063bb8c1",  # vision config IO
}
DEFAULT_RECOMMENDATION_0_2_1 = "ca0dbfc6feb30ed72337ab4af81268f15c5c9dd706511846070be360209ebe52"
TIER_CHOICE_0_2_1 = "d31a8ddf4b3440eef6170191a7ce79c4a6bd929361f7e73fd348a380579e92a7"
CONFIG_0_2_1 = "0f11dbb087a3a533d2ddcb23bb12cd845d8214ac5fede1a7dc2d448fb412ac80"  # fixed native paths
PLE_DISK_0_2_1 = "8d67ae066a0689bee978ed6cfb88b8ed272742820ed1794a796377a3557a3887"  # both IO guards false
PREP_DISK_0_2_1 = "8fefc825ebd599703c976feebf90874800c5f2902b0881a641076a3dd3a08d00"  # ready=False, no IO
DISK_0_2_1 = "fe5a78a38d49d0ac5023889f0d2d5adbfbc0e52ceaf219718b38497a9038bdc6"  # pure byte arithmetic
CPU_RECOMMENDATION_0_2_1 = "858a850c5ae584523738295e6d88b725df5031f1cbbb21204f921eefe3174436"
# v0.2.1 advisory-only: pool_workers_note reads CPU layout just for text. Never execute that probe.
POOL_NOTE_0_2_1 = "eb7b4089ef70723df2ac5bd9c0da02621ac87ffa0d1ccd5991ce61f0f59314bc"
# v0.2.1 fresh-root write projection: no earlier config, no explicit reserve, no user_args; stamp copies args.
# These IO helpers are checked, NEVER executed. Changed bodies require another review, not a guessed projection.
FRESH_WRITE_0_2_1 = {
    "write_setup_config": "c7a21347e0566ec6e13ebb82293991f94c46cba50ed1abed7d178a4d6e2f35d2",
    "carry_user_args": "e5590cc9119f0959f0736051784ee8c454b7509d27c99c3bc7f440eba2a8abfc",
    "explicit_args": "3741fe9aa1d10b8f5c3f08f6ce1e0cf6812f1e47bf3e2220d00d368a240ca4d2",
}
WRITE_CALL_0_2_1 = "8e63dba773ae3d32c9049449b6c4cf096c5f7d00fe7ba0e52684550bd6daec36"
# v0.2.1 adds the ready-pack embedding GGUF; that arm and tensor-file IO stay unreachable.
# Only its unchanged GSQ argv assignment is evaluated, exactly as for v0.1.44.1.
MODEL_ARGS_0_2_1 = "761d638da675088223e4501b3d319de8585925b7c4aa0cb53a579d07e7671b36"
# v0.2.1 user_args module: pure argv grouping/capture/stamp; fresh capture({}, ...) is empty and stamp copies args.
# Draft checks the complete module AST before relying on the fresh-write projection (no module code is executed).
USER_ARGS_0_2_1 = "e1f02bc46dfc4edd0c16a82300c327ff9e7d964a084bcc0e3bafd8f2d5e68efa"

# v0.2.2 (011c9e60), reviewed in docs/UPSTREAM.md: gpu_sel normalizes our scalar/list inputs;
# remote-cache advice remains unchanged for plain layer splits. No general pure_exec vocabulary is widened.
REVIEWED_HELPERS_0_2_2 = {
    "bbf4d50f7683de5f42d446b0d0802982f9d60c44a0a204392bfffa4d48906646": "gpu_sel",
    "6bfb60fef7092efb584a2fc052f25f8b84d3863debe02040004d5f041ce9b672": "recommend_remote_expert_opt",
    "5d41bbc51e005e058d63fce392b97711180d75409745ac6adde4fbe93306ee91": "tier_pick",
}
# Both role guards must be false: explicit --gpus returns before interactive Main/Helper/Off selection.
MULTI_CONFIG_0_2_2 = "360bbac44ee628d2e82295b28dc2d9fd9418fc4f37d7bcd3a995922fbf3d5e9c"
ROLES_CONFIG_0_2_2 = "5ec2fe77b9c37e2282f3e716df9f4f8373fa705e25051f0f2b5b1f60b3d96f84"
# Exact margin, real, need assignments as one module: retain need (real + margin), never run free_gb.
DISK_0_2_2 = "73b0a4fd10c9cfb5ad90e732694f5bbbb275f963f9724db13211d51b6ee43312"
# Only set_flag's multi-value editing changed; fresh capture/stamp is unchanged. Never execute this module.
USER_ARGS_0_2_2 = "625e4282ba491b97cd8073a9c687acc90023ecb115233cd123eb6a36b7b717ae"
USER_ARGS_0_2_27 = "50990c336ee1ea1d63ce8f3f556824631fe5a7b201525bb82f63d163d5a2ee4e"

# v0.2.3 (5c8dd322), reviewed in docs/UPSTREAM.md: bench_tips no longer prints the conversation-cache tip (engine
# 0.1.48 sizes that cache from free RAM itself, #3493). No general pure_exec vocabulary is widened.
REVIEWED_HELPERS_0_2_3 = {
    "05d188a10a65e59ba0365cd58ffa7a3d576d3023877aca3ed60dbccd434714c3": "bench_tips",
}
# Exact margin, mtp_fetch, real, need assignments as one module: a fresh root counts the MTP tensors' 5.2 GB in
# `real`; retain need (real + margin), never run free_gb.
DISK_0_2_3 = "0d2db520b5dc89ec6b45ae88bf30a822ef6ea5a1c44ee6682169aa7575a144ce"

# v0.2.7 (5e8a4cca), reviewed in docs/UPSTREAM.md: reject non-finite/sub-unit explicit RoPE factors; the GPU
# refusal's Maxwell advice is unreachable for the >=7.5 cards admitted by planning_cards.
REVIEWED_HELPERS_0_2_7 = {
    "5f7b7cf3cac4e93371dfb722d39b1aafe58d73b0a83a86cd985d67e3e61a2981": "resolve_rope",
    "454eda73ba81a3199f5ec13382876d3cd5d9e3bd9c3d0f37cd5edf1ae1c98a41": "gpu_problem",
}
# Checked, never executed: native setup now always consumes the shipped monitor requirements as well as runtime
# requirements. Pin this IO boundary and its caller, not just requirements.txt (whose bytes did not change).
RUNTIME_INPUTS_0_2_7 = {
    "runtime_packages": "b004722bb3aa164aa266d9b009bb85f846e62a15044cac9aa38b4937139afa1b",
    "requirement_lines": "367fbc3d2049d4f912e9087381356a59bb940b2da6fd19e776f978e7774073c7",
    "REQUIREMENTS": "0f146fda709be127bb86cf4ffede8a8ff60527789751b3a5215b6f4500c9080d",
    "MONITOR_REQUIREMENTS": "f7cb1bbc75fc8f5e3200682363a5bcdcc267174a15e563c7017ffb41b54a9f18",
}
RUNTIME_CALL_0_2_7 = "5c5e54935d65a0b6ede5f08219b5859e90ab7ef9edea61eaf3c9f5aec374384e"
# Reviewed from the downloaded textual 8.2.8 wheel's Requires-Dist closure for CPython 3.13 / Windows, no optional
# syntax/Jupyter/test extras. These eight pins plus textual and the unchanged 17 predecessor pins are the whole
# resolved lock; install_python uses --no-deps, and stock setup runs with PIP_NO_INDEX=1.
RUNTIME_TRANSITIVE_0_2_7 = {
    "linkify-it-py": "2.2.0",
    "markdown-it-py": "4.2.0",
    "mdit-py-plugins": "0.6.1",
    "mdurl": "0.1.2",
    "platformdirs": "4.13.7",
    "pygments": "2.21.0",
    "rich": "15.0.0",
    "typing-extensions": "4.16.0",
}

# v0.2.8 (870aedd9): the GB10 helper runs only with the selected Windows x86_64 lane's fixed is_arm64=False.
REVIEWED_HELPERS_0_2_8 = {
    "6f0fb0371f2d1a1f6b77af3105df196536cf4a01b498e2f2da35eedf9467f79d": "is_gb10",
}
# Only this exact args If-chain may call is_gb10; its DGX Spark arm stays unreachable on the selected lane.
FIXED_PLATFORM_PROBES_0_2_8 = {
    "c363d510549a35b71d9c23d59495111f808259e64d043b35df64acdb4ab8fc03",
}
# The appended HIP four-card guard must be false; its import/body is never validated or executed.
MULTI_CONFIG_0_2_8 = "778de3208b1749e4ab66129d0878c3c5863544c0b886418cf5e71a2829b905bb"
# v0.2.9 (c62d5e3a): the block gains stock's opt-in replica-profile statement, and the HIP guard now reads its
# `replica_done`. Both are sliced out: the replica guard must be false for the planned args and install's scrubbed
# environment, the HIP guard false with the replica profile not applied; neither body is validated or executed.
MULTI_CONFIG_0_2_9 = "15158c364e8f4ac9187525f1bd588c6938ab17cabdf00a713e1fe7518843f6a4"
# The replica guard reads stock's environment opt-in. It sees install's scrub of an operator shell that exports it,
# never the planning machine's environment.
REPLICA_ENV_PROBE = {"STRATA_REPLICA_PROFILE": "1"}

# All-resident Unsloth on the PRO: stock chooses an arena, NOT --resident-budget-gib. The gate and
# environment path are mandatory even if a changed statement would pass pure_exec's vocabulary.
UNSLOTH_RESIDENT_PRO = frozenset(("unsloth", model) for model in UNSLOTH_RESIDENT_SETUP_ENV)
BUDGET_LANE_0_2_9 = {
    "08703fe859ca077faf77e7981d303fad4b5c60541a72207cc9f57794b1dc7e5b",  # in_budget assignment
    "67cc0bcbdba5179f4f985316a32e7b98f133682dc233818d482b8ea064e038e9",  # resident headroom
    "cc69cfff3166380bfff40fbd185aaaae2a325e1720539ec38ee9723679dbd9b9",  # small-card threshold
    "a6c5034a1982a486ed9a65d79eba698b523756f64984e14e51a74564d5b8b425",  # stock config env
    MULTI_CONFIG_0_2_9, MODEL_ARGS_0_2_1,
}
REVIEWED_HELPERS_0_2_9_BUDGET = {
    "75b02ebc57a40746e43440f0206fdd2a8bf2695c5417f56e339a2f159e251456": "unsloth_budget",
    "4d458b460202b78075f65ceb27c54e97915c900454684646f2438a47c33361f7": "unsloth_default_env",
}
NON_PLANNING_BRANCHES_0_2_9_BUDGET = {
    "7e62c49f55a04d5f8f5166816ddaa2813f3951e04c0d1355a191dc671f49912a",  # budget/UMA: budget is None
    "ae2070346ba43fbc5ef19da544091eae0bdc8967d80807b0c3b58ac0f960634d",  # small-card: PRO is >9.5 GiB
}

# v0.2.10 (ffa80d73): fixed informational context, smaller automatic streaming threshold, and fresh-write UMA
# check. Only the exact reviewed caller may use the new helper; getattr stays confined to the disk expression.
DEFAULT_RECOMMENDATION_0_2_10 = "54d19ff492d734fc4115b22f3dec79201dc5fea21ca8274b8b7ae489ea9a22ab"
DEFAULT_RECOMMENDATION_SHAPE_0_2_10 = ("fams", "rec_fam", "names", "names.sort", "rec", "small", "rec_ctx", "rec_ctx")
REVIEWED_HELPERS_0_2_10 = {
    "fa0af2fb7cc8c53837f75c35ab4d4bbba9ec1b1d8261c083a9221e549db17e59": "kv_streaming_need_gb",
}
STREAM_NEED_0_2_10 = "654a5cf853ed979c1d335231f68453b4144b98edbbf0a8936b1ca51c08edfc76"
DISK_0_2_10 = "8581d4a42b86d6634cce8e116d303ba7e7a57609b985155c2f20e9346de4e181"
FRESH_WRITE_0_2_10 = FRESH_WRITE_0_2_1 | {
    "write_setup_config": "309ae7a7af6b22a77fb0acba3f89b42fb3af3a2f33229bd5343156f21123e3f6",
}
WRITE_CALL_0_2_10 = "5ddad3515eade95a9a9f5c0dc9bc2cc6b9893648c37477063601f301debc482f"

# v0.2.11 (c3b3f503): substitute only these literal v3.1 model-table aliases.
LITERAL_ALIASES_0_2_11 = frozenset({"UNSLOTH_V31_REVISION", "UNSLOTH_V31_ENGINE", "UNSLOTH_V31_IQ4_XS"})
REVIEWED_HELPERS_0_2_11 = {
    # Native Windows, hip=False: the Linux gfx12 exception is unreachable.
    "17ef141cc23ddefffb99d743e8465e86646a8ab3032baa7699451ac5ebb8c221": "unsloth_default_env",
    "cb18d7e1a5240d6e0ee242eb61adbbbbdf80584c358c24e918cef648077f4df9": "model_file",
    "7767bdb606295069b2e6f90c35523b46207bfa853158a703590bbd492d0ac24d": "model_quant",
    "5a2c2350f18994d1427e5ff9277dd4f5c8657cb7eac1af9ebe498c759bd93a72": "bench_tips",
    "3e78cb9621f09ee3089f08633c6b2c1958b9c3d4ce9f229c82a3feb8adaf3492": "bare_auto_is_32768",
}
FAMILIES_0_2_11 = "ccd5b88d8b1dcd8dd24533f494434e4d0b32ea5a5c2b523c17538b508c9ce58f"
DISK_0_2_11 = "b9e5b7cf8d8497e38322a8e8a847c6d9f3a25e2afa2b55d7c3225ff72ac9fe4c"
# v0.2.11 (c3b3f503): only the uenv caller changes among the mandatory planning statements.
BUDGET_LANE_0_2_11 = (BUDGET_LANE_0_2_9 - {
    "a6c5034a1982a486ed9a65d79eba698b523756f64984e14e51a74564d5b8b425",
}) | {
    "baaeb4b0d9efae3b70a07d86d9ea6ec31a0dbf46c3936376487fe0c58707e77d",
}
REVIEWED_HELPERS_0_2_11_BUDGET = {
    "cc2cd5d43f15ff47d4f60ef680d366c449c437d9e797391c25b96d3be8e4f337": "unsloth_budget",
    "0351f2ea3e2bc3e894e410968aa2c2c36959ab748b8f70ab95c8c321234966f1": "uma_holds_experts",
    "17ef141cc23ddefffb99d743e8465e86646a8ab3032baa7699451ac5ebb8c221": "unsloth_default_env",
}
# Rehashed at c3b3f503: both complete unreachable branches are unchanged, not assumed compatible.
NON_PLANNING_BRANCHES_0_2_11_BUDGET = {
    "7e62c49f55a04d5f8f5166816ddaa2813f3951e04c0d1355a191dc671f49912a",  # budget/UMA: budget is None
    "ae2070346ba43fbc5ef19da544091eae0bdc8967d80807b0c3b58ac0f960634d",  # small-card: PRO is >9.5 GiB
}
# v0.2.12 (146df3c4): only the unreachable budget/UMA informational message changes.
NON_PLANNING_BRANCHES_0_2_12 = {
    "9503fca81c10b7ba6cdfa296d89f9d95b3c14a23f6a79d8598eaf0e2b2c925a3",
}
BUDGET_LANES = (
    (BUDGET_LANE_0_2_9, REVIEWED_HELPERS_0_2_9_BUDGET, NON_PLANNING_BRANCHES_0_2_9_BUDGET),
    (BUDGET_LANE_0_2_11, REVIEWED_HELPERS_0_2_11_BUDGET, NON_PLANNING_BRANCHES_0_2_11_BUDGET),
)
NV_CHUNK_ENV_PROBE = {"STRATA_NV_CHUNK": "0", "STRATA_DEFAULTS": "026"}

# v0.2.13 (d2f09647): CUDA HC_Q8 is now the engine's UD-file default, not setup's env.
REVIEWED_HELPERS_0_2_13 = {
    "eeaf68922b864b0be412ab479d33d9b1a39fe7701f3dbf626fb066f6fd2775c0": "unsloth_default_env",
    "8cd9701f1ec8bd4b98145c50a187db40c58a4e5e35a3c7fad6ecbb1859384ebd": "engine_exe",
}
SHAPE_DECLARATION_0_2_13 = "1a8374476d484a9b52f8cbce8e8557b6f0258368abafb27d4842f6fcd3567034"
SHAPE_CLEAR_0_2_13 = "ad57306d0ede53f3ceaeae75f73cd28cc25cd2d6b80e589c115eeeec997ddcda"
MAIN_GUARDS_0_2_13 = {
    "a730d904a766d0dbd0f33ee338360254177faa3784579302be28de2b9be97d3d": "shape engine",
    "7b89250088d67ebf0d1faa7861e8524d88dee8c102ece67f0805fa12eaba97fd": "interactive feed",
    "d6ca2a1685fd673e35113a76c56439de33a800bfe260a8c71f8bb9151812b6d1": "feed drafter",
    "a9e42e8db0ec6d0304488cbc773a31998cb729e5a5f26e4d9ad9a7f775892d6d": "feed pre-scan",
}
SETUP_CONFIG_0_2_13 = "9c7d4bdc724e7aeb937b2a7410eb2dc832bb544b9c92bcf663075b5414d32494"
SETUP_CONFIG_PREAMBLE_0_2_13 = "9a131a8a96339bd2abdbf3dddd1bf1fcd7f466988aaf60da10c29dad7948d10c"
SETUP_CONFIG_IMPORTS_0_2_13 = "dd78fc637b90e919a4687b8037ffac7dd32abe36a023ff82d784119dfa3c233c"
SETUP_CONFIG_SEAM_0_2_13 = "9c2ca9efb6aa7dc70b2af85ef37e94dc0afa8f0ff30f7e83718153f5f077e681"
DEFAULT_RECOMMENDATION_0_2_13 = "acfbf04b3f09603fbb0f0b9d100b5ea39fc6535bcac7b4f58ce424bb0f9956ff"
DEFAULT_RECOMMENDATION_SHAPE_0_2_13 = (
    "fams", "feed_late", "fams", "rec_fam", "names", "names.sort", "rec", "small", "rec_ctx", "rec_ctx")
NON_PLANNING_BRANCHES_0_2_13 = {
    "6677143268acbc7c5789a93c00426e7e56d2164d5c2bd3f5709c04339d0aef36",  # other-shape neutral profile IO
}
FRESH_WRITE_0_2_13 = FRESH_WRITE_0_2_10 | {
    "write_setup_config": "2b3edcc4b0e23a51734b9a92e05a796b2cd0a8069577ab1290af0659b020ae95",
}
FRESH_WRITES = ((FRESH_WRITE_0_2_1, WRITE_CALL_0_2_1, False),
                (FRESH_WRITE_0_2_10, WRITE_CALL_0_2_10, True),
                (FRESH_WRITE_0_2_13, WRITE_CALL_0_2_10, True))

# 64524fb9: verify main, including the order and guards of P14, migration, output and update;
# never execute setup's main or filesystem/network helpers. See docs/UPSTREAM.md for install preconditions.
SETUP_MAIN_0_2_16 = "684854c3490fb6638779f6c17c834501c0be28d8e47ad2158cbe9b856d3e84b9"
SETUP_SUPPORT_0_2_16 = "c83a06c62c146c5e4f7a97c79f2590d140c3b7d1f5aea94f8c6b7ce8e4d94115"
SETUP_CONFIG_0_2_16 = "bda046f8d25f3837ea70563095f63646027d93c52e94f8937655f602970a5d16"
OPT_IN_PARALLEL_0_2_16 = "8053d464063d180dcd563504e2f10e4129cb79c547c2650c3d832abf0205b842"
EXPLICIT_MTP_0_2_16 = "ff8987d0922e543175102540b1536df9b1690ee46c750690d78709f94b228684"
MAIN_GUARDS_0_2_16 = {k: v for k, v in MAIN_GUARDS_0_2_13.items()
                      if v not in {"feed drafter", "feed pre-scan"}} | {
    "5a453702256b0c6c124c180416baa8434cf6de37384e2e4993708a27950f9af5": "feed drafter",
    "6fcc0c24505dee5991525f6af474575252ce7db6c872240a31fa979366e2d5e7": "feed pre-scan",
}
REVIEWED_HELPERS_0_2_16 = {
    "cc8b764bdcc2fbd5a8677ba3acecf9427e6a0d1dddbe928de7c5aaf64f180b75": "low_ram_needed",
    "2360917c142f94b74bb4a42b6c95afa664778e9d24b66aba4ae14aee6943e4de": "ram_short_of_arena",
    "fe41b492fb52e5886239f6ee86dff57b17fd7335b977343f33472ad93a35b0b3": "_parallel_kv_tok",
    "a90cebd00d6d8c0468cfa6862e2cb5ea46083d2305b6fa229125270dfa5c346b": "parallel_slot_gb",
    "668060d365fea515f1f10f655dd06b63dd2da9b23f1ac68ff2d05171477438be": "parallel_pinned_gb",
    "55aa230e76487d604c405f7148041bb571b2a1bc7190e149388083e4783f11d5": "parallel_ram_fits",
    "d3986dc82076fc8d03c5c3e348dbd5302cf243e7b3361ab1060de1aaa17543b4": "parallel_recommend",
    "8732b0352677fb343767fa9e93497a2b618fe327525bf5e6ae64b6beddea15c3": "parallel_note",
    "aafdc67d5563e5da35ecdefea4d8e40fe651c8dd2d17eca00e108f7e4600fe28": "bare_auto_is_32768",
}

# b28ca95e: same offline setup lane; new shape, SSD/budget, UMA and HIP arms are not admitted.
SETUP_MAIN_0_2_22 = "6333c7e2e4a7c83ec381529b9149a0da67d061606769f1e7cdf62bfd9a4f4b97"
SETUP_SUPPORT_0_2_22 = "882467463265f86e097f13923931c05327916d6da626209da16cab438b57ffaa"
SETUP_CONFIG_0_2_22 = "aaf0f17f5588f033991a67ca1b886515b4d7471946a99a65ce38772312df802d"
SETUP_CONFIG_PREAMBLE_0_2_22 = "74baa693680380ab6cf6143a91d2bd2b9dd19d32f4da0d3af6a1b027e6b0103c"
MAIN_GUARDS_0_2_22 = {k: v for k, v in MAIN_GUARDS_0_2_16.items() if v != "feed pre-scan"} | {
    "4e6b34c45c219d82505df9f473825484f8c8a71f0b145499f0845dc5bf6ed535": "feed pre-scan",
}
REVIEWED_HELPERS_0_2_22 = {
    "e065448f948afff94ca00297e839ddb739b2ea9e2c7ed362be365bcf350725e8": "unsloth_default_env",
    "4e807de0933d28c724c1b689020f4826622eba3966c6b95fb395ecf5a6184b25": "engine_exe",
    "449dc7e7f3a6f9378240a7b99c4847203fa1d8718a94fcc0819361fdc9a3db7f": "kv_streaming_need_gb",
    "d41629d046cdd9a50349c723db90f03284ba7131f94788a7fec11d6e9b31bdbf": "low_ram_vram",
    "e1ac7f7464ef2b3ff55f98aa48d474b20ff9c2203cdcbba0f471e1c2cb182a4d": "effective_vram_gb",
}
NON_PLANNING_BRANCHES_0_2_22 = {
    "076da10d01745f4718f2c287b758056f03195f6c3d94bf8629df98dc40b1313b",  # low RAM / GB10
    "0c745f88daa45b9dca489bd3962129c6c6fc03bc4069654bf1b9eca755426d2d",  # resident budget
    "0983d8e009648ef11f2a426ed2573f3750c2fb2d3ea0be7a344b242daae8069f",  # explicit / UMA VRAM reserve
    "dcc136380f80191981761814171ff9084cd255e7466c3d6a6d7961aab218a1ce",  # HIP
}
WORK_BUDGET_CALL_0_2_22 = "a3ec6a9a5732e453701aa15247bd49525a7adc6d8b0054a8b78dff3756e33e63"
FRESH_WRITE_0_2_22 = FRESH_WRITE_0_2_13 | {
    "carry_user_args": "53e9edbeb145ac4be13df44601d08b0884a1ee5878e2723c742963bd508959cf",
}

# 4560d037: explicit built-in Qwen/Coder leaves both custom-model fields at their fresh defaults.
SETUP_MAIN_0_2_23 = "08ef9c5b72b59ae04c326654c07d262d89f504ec0ce5eea16f9b73979d9850cb"
SETUP_SUPPORT_0_2_23 = "f83958aaba4a24cd46d0830aca065d824f3716b54f65719d10b9a795b08b09d6"
MAIN_GUARDS_0_2_23 = {k: v for k, v in MAIN_GUARDS_0_2_22.items() if v != "feed pre-scan"} | {
    "2d3b95569f30c9e3ae47466e8a188a39125653dec595b9d0c50204a3af7bf657": "feed pre-scan",
}
FRESH_WRITE_0_2_23 = FRESH_WRITE_0_2_22 | {
    "write_setup_config": "562ddc14102c7f5989b287b7b20a9f8471b49c451c6ed2922fd1d3a72a2347f0",
}

# 117c554a: explicit Qwen/Coder skips the new family branches; the local engine and write paths are unchanged.
SETUP_MAIN_0_2_27 = "57684ad67c62949222a5b99e3a9cb3ac90ee0858b2aca848b39e107e98c52ca7"
SETUP_SUPPORT_0_2_27 = "743edbe28aa21aef484c23713b63df16d1398e186934f30a7d0036dad9cf0733"
REVIEWED_HELPERS_0_2_27 = {k: v for k, v in REVIEWED_HELPERS_0_2_22.items() if v != "engine_exe"} | {
    "65a9a1adb38ace478cc5ba6f35bf7d67d3764a5f8a27533d18b0130739b3d6f8": "engine_exe",
}
MAIN_GUARDS_0_2_27 = {k: v for k, v in MAIN_GUARDS_0_2_23.items() if v != "feed pre-scan"} | {
    "b4e692c9d4def88cfb8a51dc6fbdf47399178c5e36fab4506631d6b87c976666": "feed pre-scan",
}
FRESH_WRITE_0_2_27 = FRESH_WRITE_0_2_23 | {
    "write_setup_config": "7aefabc3e09a22f40c05b1089068d1e14987b29ff2f3d4d81a62a268e30abd19",
}

# e654c315: Qwen4 dispatches before the generic pack stamp. The writer adds state_epoch.
SETUP_MAIN_0_2_28 = "14cb555e9adce8a0067bb656b42a9b7d048a79306f56a9af97f89f9890194bb9"
FRESH_WRITE_0_2_28 = FRESH_WRITE_0_2_27 | {
    "write_setup_config": "46e2c944a868f7732515699014c3df0a5ea27d6a1fa1d8c6ee45c2060f58c351",
}

# Select the latest applicable setup family. Exact server/engine reviews are a separate boundary.
FLAT_SETUP_REVIEW = {
    "config": (SETUP_CONFIG_0_2_13, SETUP_CONFIG_PREAMBLE_0_2_13),
    "guards": MAIN_GUARDS_0_2_13,
    "fresh_writes": FRESH_WRITES,
}
TERMINAL_SETUP_REVIEWS = {
    (0, 2, 16): FLAT_SETUP_REVIEW | {
        "entry": (SETUP_MAIN_0_2_16, SETUP_SUPPORT_0_2_16),
        "config": (SETUP_CONFIG_0_2_16, SETUP_CONFIG_PREAMBLE_0_2_13),
        "guards": MAIN_GUARDS_0_2_16,
    },
    (0, 2, 22): {
        "entry": (SETUP_MAIN_0_2_22, SETUP_SUPPORT_0_2_22),
        "config": (SETUP_CONFIG_0_2_22, SETUP_CONFIG_PREAMBLE_0_2_22),
        "guards": MAIN_GUARDS_0_2_22,
        "fresh_writes": ((FRESH_WRITE_0_2_22, WRITE_CALL_0_2_10, True),),
        "helpers": (REVIEWED_HELPERS_0_2_22,),
        "non_planning": NON_PLANNING_BRANCHES_0_2_22,
        "work_budget": WORK_BUDGET_CALL_0_2_22,
    },
}
TERMINAL_SETUP_REVIEWS[(0, 2, 23)] = TERMINAL_SETUP_REVIEWS[(0, 2, 22)] | {
    "entry": (SETUP_MAIN_0_2_23, SETUP_SUPPORT_0_2_23),
    "guards": MAIN_GUARDS_0_2_23,
    "fresh_writes": ((FRESH_WRITE_0_2_23, WRITE_CALL_0_2_10, True),),
}
TERMINAL_SETUP_REVIEWS[(0, 2, 27)] = TERMINAL_SETUP_REVIEWS[(0, 2, 23)] | {
    "entry": (SETUP_MAIN_0_2_27, SETUP_SUPPORT_0_2_27),
    "guards": MAIN_GUARDS_0_2_27,
    "fresh_writes": ((FRESH_WRITE_0_2_27, WRITE_CALL_0_2_10, True),),
    "helpers": (REVIEWED_HELPERS_0_2_27,),
}
TERMINAL_SETUP_REVIEWS[(0, 2, 28)] = TERMINAL_SETUP_REVIEWS[(0, 2, 27)] | {
    "entry": (SETUP_MAIN_0_2_28, SETUP_SUPPORT_0_2_27),
    "fresh_writes": ((FRESH_WRITE_0_2_28, WRITE_CALL_0_2_10, True),),
}


def reviewed_hash(node) -> str:
    """SHA-256 of a statement's full AST dump, the same on every supported Python.

    Python 3.13 made `ast.dump` omit None and empty-list fields unless `show_empty=True`; 3.12 always prints them.
    The reviewed hashes above are of the full form, so CI (3.12) and dev-env (3.13) admit the same statements.
    """
    full = {"show_empty": True} if sys.version_info >= (3, 13) else {}
    return sha256_bytes(ast.dump(node, include_attributes=False, **full).encode())


REVIEWED_LEGACY_HELPERS = (REVIEWED_HELPERS_0_1_40_2 | REVIEWED_HELPERS_0_1_42 | REVIEWED_HELPERS_0_1_44
                           | REVIEWED_HELPERS_0_2_1 | REVIEWED_HELPERS_0_2_2 | REVIEWED_HELPERS_0_2_3
                           | REVIEWED_HELPERS_0_2_7 | REVIEWED_HELPERS_0_2_8 | REVIEWED_HELPERS_0_2_9_BUDGET
                           | REVIEWED_HELPERS_0_2_10 | REVIEWED_HELPERS_0_2_11 | REVIEWED_HELPERS_0_2_11_BUDGET
                           | REVIEWED_HELPERS_0_2_13)


def run_reviewed(tree, names, ns, helpers=REVIEWED_LEGACY_HELPERS) -> None:
    """Define stock helpers whose loops pure_exec refuses, each only as its reviewed body."""
    for name in names:
        node = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name), None)
        if node is None or helpers.get(reviewed_hash(node)) != name:
            raise Incomplete(f"stock {name} is missing or changed; review required")
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<stock-setup-helper>", "exec",
                     flags=__import__("__future__").annotations.compiler_flag), ns)


class Incomplete(ValueError):
    """Metadata cannot establish a complete answer or an immutable pin."""


class RateLimited(Incomplete):
    """Stop the whole command at the first exhausted quota; never retry or discover credentials."""


def version(tag):
    parsed = release_version(tag)
    if parsed is None:
        raise Incomplete(f"not a supported release tag: {tag}")
    return (*parsed[:3], parsed[3] if len(parsed) == 4 else -1, 0 if prerelease_tag(tag) else 1)


def auth_token():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        try:
            result = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True,
                                    stdin=subprocess.DEVNULL, timeout=10)
            token = result.stdout.strip() if result.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            pass
    return token


def urllib_transport(url, headers):
    """Transport contract: return (decoded JSON, lower-case response headers), or raise."""
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=45) as response:
        raw = response.read(16 * 1024 * 1024 + 1)
        size = response.headers.get("Content-Length")
        if len(raw) > 16 * 1024 * 1024 or (size is not None and len(raw) != int(size)):
            raise Incomplete("truncated API response")
        return json.loads(raw), {k.lower(): v for k, v in response.headers.items()}


class API:
    def __init__(self, transport=urllib_transport, token=None, *, allow_github=True):
        self.transport, self.token = transport, token
        self.allow_github = allow_github
        self._cache = {}  # Per invocation only; mutable endpoints are always revalidated over HTTP.

    def get(self, url):
        if not self.allow_github and url.startswith(GITHUB + "/"):
            raise Incomplete("GitHub API disabled; no fallback from download inventory")
        if not url.startswith((GITHUB + "/", HF + "/api/")):
            raise Incomplete("unexpected metadata origin")
        headers = {"Accept": "application/json", "User-Agent": "omp-strata-upstream-watch"}
        if url.startswith(GITHUB + "/"):
            headers["X-GitHub-Api-Version"] = "2022-11-28"
            if self.token:
                headers["Authorization"] = "Bearer " + self.token
        cached = self._cache.get(url)
        if cached:
            headers["If-None-Match"] = cached[1]["etag"]
        try:
            data, response_headers = self.transport(url, headers)
        except urllib.error.HTTPError as exc:
            response_headers = {k.lower(): v for k, v in (exc.headers or {}).items()}
            if exc.code == 304:
                if not cached:
                    raise Incomplete("API returned 304 without a validated cached response") from None
                data = copy.deepcopy(cached[0])
                # A 304 commonly omits Link. Retain the validated page boundary, not just its JSON.
                response_headers = cached[1] | response_headers
            elif exc.code in (403, 429) and response_headers.get("x-ratelimit-remaining") == "0":
                try:
                    reset = dt.datetime.fromtimestamp(int(response_headers["x-ratelimit-reset"]),
                                                       dt.timezone.utc).isoformat().replace("+00:00", "Z")
                except (KeyError, ValueError, OverflowError, OSError):
                    reset = "unavailable (missing or invalid X-RateLimit-Reset)"
                raise RateLimited(f"API rate limit exhausted; reset {reset}; no retry or credential fallback attempted") from None
            else:
                raise Incomplete(f"API response unavailable or incomplete (HTTP {exc.code})") from None
        except (OSError, ValueError, TimeoutError, http.client.HTTPException) as exc:
            raise Incomplete(f"API response unavailable or incomplete ({type(exc).__name__})") from None
        if response_headers.get("etag"):
            self._cache[url] = (copy.deepcopy(data), dict(response_headers))
        else:
            self._cache.pop(url, None)
        return data, response_headers

    def pages(self, url):
        rows, seen = [], set()
        origin = urllib.parse.urlsplit(url).netloc
        for _ in range(50):
            if url in seen or urllib.parse.urlsplit(url).netloc != origin:
                raise Incomplete("invalid API pagination")
            seen.add(url)
            data, headers = self.get(url)
            if not isinstance(data, list):
                raise Incomplete("API list missing")
            rows.extend(data)
            links = re.findall(r'<([^>]+)>;\s*rel="next"', headers.get("link", ""))
            if not links:
                # A full requested page without pagination metadata is not evidence of the end.
                if len(data) >= 100:
                    raise Incomplete("full API page without a next/end boundary")
                return rows
            if len(links) != 1 or not data:
                raise Incomplete("inconsistent API pagination")
            url = links[0]
        raise Incomplete("API pagination limit reached")

    def commit(self, repo, tag):
        version(tag)
        data, _ = self.get(f"{GITHUB}/repos/{repo}/git/ref/tags/{tag}")
        obj = data.get("object", {}) if isinstance(data, dict) else {}
        if not isinstance(obj, dict) or not SHA40.fullmatch(str(obj.get("sha", ""))):
            raise Incomplete(f"{repo} {tag}: tag ref has no immutable object SHA")
        if obj.get("type") == "commit":
            return obj["sha"], None
        if obj.get("type") != "tag":
            raise Incomplete(f"{repo} {tag}: tag must point to a commit or an annotated tag")
        annotated, _ = self.get(f"{GITHUB}/repos/{repo}/git/tags/{obj['sha']}")
        peeled = annotated.get("object", {}) if isinstance(annotated, dict) else {}
        if (not isinstance(annotated, dict) or annotated.get("sha") != obj["sha"]
                or annotated.get("tag") != tag or not isinstance(peeled, dict)
                or peeled.get("type") != "commit" or not SHA40.fullmatch(str(peeled.get("sha", "")))):
            raise Incomplete(f"{repo} {tag}: annotated tag identity or commit target is invalid")
        return peeled["sha"], obj["sha"]

    def assets(self, repo, tag, names):
        release, _ = self.get(f"{GITHUB}/repos/{repo}/releases/tags/{tag}")
        if (not isinstance(release, dict) or release.get("tag_name") != tag or release.get("draft") is not False
                or release.get("prerelease") is not False or prerelease_tag(tag)
                or not isinstance(release.get("id"), int)):
            raise Incomplete(f"{repo} {tag}: stable published release missing")
        assets = self.pages(f"{GITHUB}/repos/{repo}/releases/{release['id']}/assets?per_page=100")
        out = {}
        for name in names:
            hits = [a for a in assets if isinstance(a, dict) and a.get("name") == name]
            if len(hits) != 1:
                raise Incomplete(f"{repo} {tag}: asset {name} missing or duplicated")
            a = hits[0]
            digest = str(a.get("digest", ""))
            url = f"https://github.com/{repo}/releases/download/{tag}/{name}"
            if (not digest.startswith("sha256:") or not SHA256.fullmatch(digest[7:])
                    or type(a.get("size")) is not int or a["size"] <= 0 or a.get("browser_download_url") != url):
                raise Incomplete(f"{repo} {tag}: asset {name} has no complete immutable pin")
            out[name] = {"url": url, "file": name, "bytes": a["size"], "sha256": digest[7:],
                         "sha256_source": f"GitHub release asset digest for {repo} {tag}"}
        return out


SOURCE_IDENTITY = ("repository", "release_id", "tag", "peeled_commit", "tag_object_sha", "assets", "published_at",
                   "prerelease", "github_prerelease", "github_immutable")


def remote_tag(repo, tag):
    """Public Git transport only, outside any checkout and without credential/config discovery."""
    version(tag)
    if repo not in REPOS.values():
        raise Incomplete("unreviewed Git repository")
    ref = f"refs/tags/{tag}"
    with tempfile.TemporaryDirectory(prefix="strata-public-git-") as home:
        env = {"PATH": os.environ.get("PATH", os.defpath), "HOME": home, "GIT_CONFIG_GLOBAL": os.devnull,
               "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"}
        try:
            result = subprocess.run(["git", "-c", "credential.helper=", "ls-remote", "--tags",
                                     f"https://github.com/{repo}.git", ref, ref + "^{}"],
                                    cwd=home, env=env, capture_output=True, text=True,
                                    stdin=subprocess.DEVNULL, timeout=45)
        except (OSError, subprocess.TimeoutExpired):
            raise Incomplete("public git ls-remote unavailable; no GitHub API fallback") from None
    if result.returncode:
        raise Incomplete("public git ls-remote refused; no GitHub API fallback")
    refs = {}
    for line in result.stdout.splitlines():
        fields = line.split()
        if (len(fields) != 2 or not re.fullmatch(r"[0-9a-f]{40}", fields[0])
                or fields[1] not in (ref, ref + "^{}") or fields[1] in refs):
            raise Incomplete("git ls-remote tag identity is malformed or ambiguous")
        refs[fields[1]] = fields[0]
    if ref not in refs:
        raise Incomplete("git ls-remote did not resolve the selected tag")
    return (refs[ref + "^{}"], refs[ref]) if ref + "^{}" in refs else (refs[ref], None)


class ReleaseRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urlsplit(newurl)
        if (target.scheme != "https" or target.username or target.password or target.port not in (None, 443)
                or target.hostname not in {"github.com", "release-assets.githubusercontent.com",
                                           "objects.githubusercontent.com", "github-releases.githubusercontent.com"}):
            raise Incomplete("release download redirect refused; no GitHub API or external-host fallback")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class DownloadInventory:
    """Checksum-indexed release downloads; never synthesize REST IDs, flags or publication timestamps."""
    def __init__(self, scratch, *, platform="windows-x86_64", backend="cuda", variant=None,
                 engine_archive=None, opener=None, resolve_tag=remote_tag):
        self.scratch, self.engine_archive = Path(scratch), engine_archive
        self.selection = {"platform": platform, "backend": backend, "variant": variant}
        self.opener = opener or urllib.request.build_opener(ReleaseRedirects()).open
        self.resolve_tag = resolve_tag
        self.archive_path = None

    def read(self, url):
        try:
            with self.opener(urllib.request.Request(url, headers={"User-Agent": "omp-strata-upstream-watch"}),
                             timeout=45) as response:
                body = response.read(16 * 1024 * 1024 + 1)
                length = response.headers.get("Content-Length")
                if len(body) > 16 * 1024 * 1024 or (length is not None and int(length) != len(body)):
                    raise Incomplete("release download inventory is oversized or incomplete")
                return body
        except (OSError, ValueError, TimeoutError, http.client.HTTPException) as exc:
            if isinstance(exc, Incomplete):
                raise
            raise Incomplete("release download inventory unavailable; no GitHub API fallback") from None

    def _verified_download(self, asset, *, kind, out=None):
        digest, size = hashlib.sha256(), 0
        try:
            with self.opener(urllib.request.Request(asset["url"], headers={"User-Agent": "omp-strata-upstream-watch"}),
                             timeout=45) as response:
                length = response.headers.get("Content-Length")
                while block := response.read(CHUNK):
                    digest.update(block)
                    size += len(block)
                    if out is not None:
                        out.write(block)
                if length is not None and int(length) != size:
                    raise Incomplete(f"{kind} download is incomplete")
        except (OSError, ValueError, TimeoutError, http.client.HTTPException) as exc:
            if isinstance(exc, Incomplete):
                raise
            raise Incomplete(f"{kind} download unavailable; no retry or API fallback") from None
        if not size or digest.hexdigest() != asset["sha256"]:
            raise Incomplete(f"{kind} bytes differ from SHA256SUMS.txt")
        return size

    def archive(self, asset):
        dest = Path(self.engine_archive) if self.engine_archive is not None else self.scratch / asset["name"]
        if dest.is_symlink():
            raise Incomplete("engine archive must not be a symlink")
        if dest.exists():
            if sha256_file(dest) != asset["sha256"]:
                raise Incomplete("engine archive bytes differ from SHA256SUMS.txt")
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            # A failed transfer never occupies the final name; publishing uses an exclusive link.
            with tempfile.NamedTemporaryFile(dir=dest.parent, prefix=".strata-engine-", delete=True) as out:
                self._verified_download(asset, kind="engine archive", out=out)
                out.flush()
                os.link(out.name, dest)
        self.archive_path = dest
        return dest.stat().st_size

    def _checksums(self, base):
        sums = self.read(base + "SHA256SUMS.txt")
        digests = {}
        for line in sums.decode("utf-8").splitlines():
            if not line.strip():
                continue
            row = re.fullmatch(r"([0-9a-f]{64}) [ *]([A-Za-z0-9][A-Za-z0-9._-]*)", line)
            if not row or row[2] in digests:
                raise Incomplete("SHA256SUMS.txt has malformed or duplicate asset names/digests")
            digests[row[2]] = row[1]
        if not digests:
            raise Incomplete("SHA256SUMS.txt inventory is empty")
        return sums, digests

    def omp_assets(self, tag, names):
        """Verify stock OMP's published checksums and count bytes without saving a second binary copy."""
        version(tag)
        repo = REPOS["omp"]
        base = f"https://github.com/{repo}/releases/download/{tag}/"
        sums, digests = self._checksums(base)
        if missing := next((name for name in names if name not in digests), None):
            raise Incomplete(f"OMP SHA256SUMS.txt lacks {missing}; no GitHub API fallback")
        pins = {}
        snapshot = {"repository": repo, "tag": tag, "provenance": "github-release-downloads"}
        for name in names:
            asset = {"name": name, "url": base + name, "sha256": digests[name]}
            asset["bytes"] = self._verified_download(asset, kind=f"OMP {name}")
            pins[name] = artifact_pin(snapshot, asset)
        if self.read(base + "SHA256SUMS.txt") != sums:
            raise Incomplete("OMP release checksums changed during download discovery")
        return pins

    def discover(self, repo, tag, *, allow_prerelease=False):
        return self._discover(repo, tag, allow_prerelease=allow_prerelease, select_engine=select_strata_assets)

    def _discover(self, repo, tag, *, allow_prerelease=False, select_engine):
        version(tag)
        if repo != REPOS["strata"]:
            raise Incomplete("download inventory supports the selected Strata release only")
        if prerelease_tag(tag) and not allow_prerelease:
            return {"state": "skipped", "tag": tag, "reason": "prerelease tag"}
        before = self.resolve_tag(repo, tag)
        base = f"https://github.com/{repo}/releases/download/{tag}/"
        sums, digests = self._checksums(base)
        documents = {"SHA256SUMS.txt": {"url": base + "SHA256SUMS.txt", "sha256": sha256_bytes(sums), "bytes": len(sums)}}

        def document(name):
            if name not in digests:
                raise Incomplete(f"SHA256SUMS.txt lacks {name}; no GitHub API fallback")
            body = self.read(base + name)
            if sha256_bytes(body) != digests[name]:
                raise Incomplete(f"{name} bytes differ from SHA256SUMS.txt")
            documents[name] = {"url": base + name, "sha256": digests[name], "bytes": len(body)}
            return body

        latest = json.loads(document("latest.json"))
        if (not isinstance(latest, dict) or latest.get("version") != tag.removeprefix("v")
                or not isinstance(latest.get("platforms"), dict)
                or schema_errors(latest.get("pub_date"), {"type": "string", "format": "date-time"})):
            raise Incomplete("latest.json does not identify the selected release")
        for row in latest["platforms"].values():
            if not isinstance(row, dict) or not isinstance(row.get("url"), str):
                raise Incomplete("latest.json platform inventory is malformed")
            name = row["url"].rsplit("/", 1)[-1]
            if (row["url"] not in (base + name, f"https://github.com/{repo}/releases/latest/download/{name}")
                    or name not in digests or row.get("sha256") != digests[name]
                    or type(row.get("size")) is not int or row["size"] <= 0):
                raise Incomplete("latest.json platform inventory disagrees with SHA256SUMS.txt")
        declared_sizes = {}
        if "install-manifest.txt" in digests:
            for line in document("install-manifest.txt").decode("utf-8").splitlines():
                fields = line.split()
                if (len(fields) != 5 or fields[2] in declared_sizes or fields[2] not in digests
                        or fields[3] != digests[fields[2]] or not fields[4].isdigit() or int(fields[4]) <= 0):
                    raise Incomplete("install-manifest.txt inventory disagrees with SHA256SUMS.txt")
                declared_sizes[fields[2]] = int(fields[4])
        assets = [{"name": name, "url": base + name, "sha256": digest,
                   "bytes": documents[name]["bytes"] if name in documents else None}
                  for name, digest in sorted(digests.items())]
        snapshot = {"provenance": "github-release-downloads", "repository": repo, "tag": tag,
                    "peeled_commit": before[0], "tag_object_sha": before[1], "prerelease": prerelease_tag(tag),
                    "assets": assets, "documents": documents,
                    "latest": {"version": latest["version"], "pub_date": latest["pub_date"]}}
        if select_engine is not None:
            try:
                engine = select_engine(snapshot, **self.selection)["engine"]
            except Incomplete as exc:
                raise Incomplete(f"SHA256SUMS.txt inventory: {exc}; no GitHub API fallback") from None
            engine["bytes"] = self.archive(engine)
            if engine["name"] in declared_sizes and engine["bytes"] != declared_sizes[engine["name"]]:
                raise Incomplete("engine archive size differs from verified install-manifest.txt")
        if self.read(base + "SHA256SUMS.txt") != sums or self.resolve_tag(repo, tag) != before:
            raise Incomplete("release checksums or tag changed during download discovery")
        return snapshot


def frozen_inventory(rows, repo, tag):
    """Freeze every asset, including publisher-unhashed objects which are not installable pins."""
    if not isinstance(rows, list) or not rows:
        raise Incomplete("release assets unavailable")
    assets, names, identifiers = [], set(), set()
    for row in rows:
        if not isinstance(row, dict):
            raise Incomplete("release asset identity unavailable")
        name, identifier, size, digest = (row.get(key) for key in ("name", "id", "size", "digest"))
        if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name)
                or name in names or type(identifier) is not int or identifier <= 0 or identifier in identifiers
                or type(size) is not int or size <= 0 or row.get("state") != "uploaded"):
            raise Incomplete("release asset identity/size unavailable or duplicated")
        if digest is not None and (not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest)):
            raise Incomplete("release asset publisher digest is invalid")
        url = f"https://github.com/{repo}/releases/download/{tag}/{name}"
        if row.get("browser_download_url") != url:
            raise Incomplete("release asset download URL does not match its source identity")
        names.add(name)
        identifiers.add(identifier)
        assets.append({"id": identifier, "name": name, "bytes": size,
                       "sha256": digest[7:] if digest is not None else None, "url": url})
    return sorted(assets, key=lambda asset: asset["name"])


def discover_release(api, repo, tag, *, allow_prerelease=False, downloads=None):
    """Cross-check both release identities, all asset pages and the tag before/after discovery."""
    if downloads is not None:
        return downloads.discover(repo, tag, allow_prerelease=allow_prerelease)
    version(tag)
    base = f"{GITHUB}/repos/{repo}"
    release, _ = api.get(f"{base}/releases/tags/{urllib.parse.quote(tag, safe='')}")
    if (not isinstance(release, dict) or release.get("tag_name") != tag
            or type(release.get("id")) is not int or release["id"] <= 0
            or type(release.get("draft")) is not bool or type(release.get("prerelease")) is not bool):
        raise Incomplete("release identity/flags unavailable")
    if release["draft"]:
        return {"state": "skipped", "tag": tag, "reason": "draft"}
    prerelease = release["prerelease"] or prerelease_tag(tag)
    if prerelease and not allow_prerelease:
        return {"state": "skipped", "tag": tag, "reason": "prerelease"}
    if (type(release.get("immutable")) is not bool
            or schema_errors(release.get("published_at"), {"type": "string", "format": "date-time"})):
        raise Incomplete("release publication time/immutability flag unavailable")
    commit, tag_object = api.commit(repo, tag)
    assets = frozen_inventory(api.pages(f"{base}/releases/{release['id']}/assets?per_page=100"), repo, tag)
    if frozen_inventory(release.get("assets"), repo, tag) != assets:
        raise Incomplete("release asset listing is incomplete or changed during discovery")
    by_id, _ = api.get(f"{base}/releases/{release['id']}")
    final_ref, _ = api.get(f"{base}/git/ref/tags/{urllib.parse.quote(tag, safe='')}")
    final_object = final_ref.get("object", {}) if isinstance(final_ref, dict) else {}
    # Re-read the mutable ref, not the same immutable annotated object twice. A changed ref still refuses.
    expected_object = {"type": "tag", "sha": tag_object} if tag_object else {"type": "commit", "sha": commit}
    fields = ("id", "tag_name", "published_at", "draft", "prerelease", "immutable")
    if (not isinstance(by_id, dict)
            or any(type(by_id.get(key)) is not type(release[key]) or by_id.get(key) != release[key] for key in fields)
            or frozen_inventory(by_id.get("assets"), repo, tag) != assets
            or not isinstance(final_object, dict)
            or any(final_object.get(key) != value for key, value in expected_object.items())):
        raise Incomplete("release identity or tag changed during discovery")
    return {"repository": repo, "release_id": release["id"], "tag": tag, "peeled_commit": commit,
            "tag_object_sha": tag_object, "assets": assets, "published_at": release["published_at"],
            "prerelease": prerelease, "github_prerelease": release["prerelease"],
            "github_immutable": release["immutable"]}


def assert_same_release(frozen, snapshot):
    """Historical schema-1 evidence stays byte-for-byte intact; new records bind asset IDs too."""
    if "provenance" in frozen or "provenance" in snapshot:
        if frozen.get("provenance") != snapshot.get("provenance"):
            raise Incomplete("frozen release provenance differs; download inventory cannot attest REST identities")
        if frozen != snapshot:
            raise Incomplete("moved tag or changed release/assets: frozen evidence was not modified")
        return
    if frozen.get("schema_version") == 1:
        expected = {key: snapshot[key] for key in SOURCE_IDENTITY[:7]}
        expected["assets"] = [{"name": asset["name"], "size": asset["bytes"],
                               "digest": "sha256:" + asset["sha256"] if asset["sha256"] else None}
                              for asset in snapshot["assets"]]
        keys = SOURCE_IDENTITY[:7]
    else:
        expected, keys = snapshot, SOURCE_IDENTITY
    if any(frozen.get(key) != expected[key] for key in keys):
        raise Incomplete("moved tag or changed release/assets: frozen evidence was not modified")


def campaign_name(tag, omp_tag=None):
    """The one file name of a campaign identity, whichever way either tag is written: `v<engine>[+omp<client>].json`."""
    version(tag)  # Also prevents a tag from becoming a path traversal.
    name = "v" + tag.removeprefix("v")
    if omp_tag is not None:
        version(omp_tag)
        name += "+omp" + omp_tag.removeprefix("v")
    return name + ".json"


def frozen_campaigns(root):
    """Use the stored-campaign identity boundary, translating its refusal to the draft command's error."""
    # Local import: campaign's metadata intake uses this module's release-discovery primitives.
    from scripts.campaign import campaigns

    try:
        return campaigns(root)
    except ValueError as exc:
        raise Incomplete(str(exc)) from None


def check_frozen_release(root, snapshot):
    for record in frozen_campaigns(root):
        if version(record["tag"]) == version(snapshot["tag"]):
            assert_same_release(record, snapshot)


def client_matches(frozen, commit, artifacts):
    """Client pins (commit and every pinned asset's URL, size and digest) are exactly a frozen OMP snapshot's."""
    assets = {asset["name"]: asset for asset in frozen["assets"]}
    return commit == frozen["peeled_commit"] and isinstance(artifacts, dict) and bool(artifacts) and all(
        isinstance(pin, dict) and pin.get("file") in assets
        and (pin.get("url"), pin.get("bytes"), pin.get("sha256")) == tuple(
            assets[pin["file"]][key] for key in ("url", "bytes", "sha256"))
        for pin in artifacts.values())


def check_frozen_client(root, omp_tag, commit, tag_object_sha, artifacts):
    """Every tuple campaign naming `omp_tag` froze one client release; a derived candidate uses exactly it."""
    for record in frozen_campaigns(root):
        if record.get("omp_tag") is None or version(record["omp_tag"]) != version(omp_tag):
            continue
        if (record["omp_release"]["tag_object_sha"] != tag_object_sha
                or not client_matches(record["omp_release"], commit, artifacts)):
            name = campaign_name(record["tag"], record["omp_tag"])
            raise Incomplete(f"OMP {omp_tag} differs from the frozen client in {name}; "
                             "frozen evidence was not modified")


def select_strata_assets(snapshot, *, platform="windows-x86_64", backend="cuda", variant=None, family=None):
    """Select package names, not a runnable profile or a claim about an unobserved host's driver."""
    assets = snapshot["assets"]
    if family == "deepseek41":
        from omp_strata import dsv41
        found = [a for a in assets if a["name"] == dsv41.PACKAGE_NAME]
        if len(found) != 1 or (platform, backend, variant) != ("windows-x86_64", "cuda", "cuda13"):
            raise Incomplete("DeepSeek package missing, ambiguous or outside reviewed platform")
        return {"layout": "dsv41", "component_version": dsv41.ENGINE_VERSION, "platform": platform,
                "backend": backend, "variant": variant, "dsv41": found[0]}
    legacy = [a for a in assets if a["name"] == "strata-windows-x64.zip"]
    if legacy:
        if len(legacy) != 1 or platform != "windows-x86_64" or backend != "cuda" or variant not in (None, "cuda13"):
            raise Incomplete("legacy single-zip lane is Windows x86_64 CUDA 13 only")
        return {"layout": "single-zip", "engine": legacy[0]}
    return _select_qwen_component(snapshot, platform=platform, backend=backend, variant=variant)


def _select_qwen_component(snapshot, *, platform, backend, variant, component_version=None):
    if platform != "windows-x86_64" or backend != "cuda" or variant not in ("cuda12", "cuda13"):
        raise Incomplete("component selection requires Windows x86_64, cuda and an explicit cuda12/cuda13 variant")
    if component_version is not None:
        name = archive_name(component_version, platform, backend, variant)
        engines = [(component_version, a) for a in snapshot["assets"] if a["name"] == name]
    else:
        pattern = re.compile(r"strata-engine-([0-9]+[.][0-9]+[.][0-9]+(?:[.][0-9]+)?)-"
                             + re.escape(f"{platform}-{backend}-{variant}") + r"\.tar\.gz")
        engines = [(match[1], a) for a in snapshot["assets"] if (match := pattern.fullmatch(a["name"]))]
    if len(engines) != 1:
        raise Incomplete("engine component tarball is missing or ambiguous")
    component_version, engine = engines[0]
    return {"layout": "components", "component_version": component_version, "platform": platform,
            "backend": backend, "variant": variant, "engine": engine}


def _strata_release_assets(api, tag, *, platform, backend, variant, allow_prerelease=False, downloads=None,
                          candidate_only=False):
    """Freeze the app inventory and, when stock names another tag, the selected engine's own inventory."""
    repo, component_id = REPOS["strata"], QWEN_FORMAT.component_id
    engine_tag = strata_profile.engine_release_tag(tag, component_id)
    options = {"platform": platform, "backend": backend, "variant": variant}
    snapshot = (downloads._discover(repo, tag, allow_prerelease=allow_prerelease, select_engine=None)
                if downloads is not None and engine_tag != tag else
                discover_release(api, repo, tag, allow_prerelease=allow_prerelease, downloads=downloads))
    if snapshot.get("state") == "skipped":
        reason = snapshot["reason"]
        raise Incomplete("candidate release skipped: " + reason if candidate_only else
                         "release skipped: " + reason + "; prereleases require --allow-prerelease")
    if engine_tag == tag:
        return snapshot, snapshot, select_strata_assets(snapshot, **options)
    review = _component_engine_review_entry(tag, COMPONENT_ENGINE_SOURCE_REVIEWS, component_id)

    def select(release, **selection):
        return _select_qwen_component(release, component_version=review["engine_version"], **selection)

    engine_snapshot = (downloads._discover(repo, engine_tag, allow_prerelease=False, select_engine=select)
                       if downloads is not None else discover_release(api, repo, engine_tag))
    if engine_snapshot.get("peeled_commit") != review["release_commit"] or engine_snapshot["prerelease"]:
        raise Incomplete("mapped engine release differs from the reviewed stock release")
    return snapshot, engine_snapshot, select(engine_snapshot, **options)


def _check_frozen_strata_releases(root, snapshot, engine_snapshot):
    check_frozen_release(root, snapshot)
    if engine_snapshot is not snapshot:
        check_frozen_release(root, engine_snapshot)


def artifact_pin(snapshot, asset):
    if asset["sha256"] is None:
        raise Incomplete(f"{asset['name']}: no complete immutable pin for installation")
    source = (f"SHA256SUMS.txt at https://github.com/{snapshot['repository']}/releases/download/{snapshot['tag']}/"
              "SHA256SUMS.txt; downloaded bytes verified" if snapshot.get("provenance") == "github-release-downloads"
              else f"GitHub release asset digest for {snapshot['repository']} {snapshot['tag']}")
    if type(asset["bytes"]) is not int or asset["bytes"] <= 0:
        raise Incomplete(f"{asset['name']}: bytes have not been verified for installation")
    return {"url": asset["url"], "file": asset["name"], "bytes": asset["bytes"], "sha256": asset["sha256"],
            "sha256_source": source}


def git(src, *args, binary=False):
    result = subprocess.run(["git", "-C", str(src), *args], capture_output=True, text=not binary,
                            stdin=subprocess.DEVNULL, timeout=30)
    if result.returncode:
        raise Incomplete(f"local Strata revision or source file unavailable: {args[-1]}")
    return result.stdout


def stock_file(src, commit, tag, path, *, binary=False):
    """Read the immutable object, resolving its repository path at *its* release."""
    spec = f"{commit}:{stock_relpath(tag, path)}"
    return git(src, "show", spec, binary=True) if binary else git(src, "show", spec)


def git_blob(src, commit, path):
    """Read an optional tracked source at the immutable commit, never the checkout's working files."""
    result = subprocess.run(["git", "-C", str(src), "cat-file", "-e", f"{commit}:{path}"],
                            capture_output=True, stdin=subprocess.DEVNULL, timeout=30)
    return None if result.returncode else git(src, "show", f"{commit}:{path}")


def literal_constants(source, names):
    assignments = {node.targets[0].id: node.value for node in ast.parse(source).body
                   if isinstance(node, ast.Assign) and len(node.targets) == 1
                   and isinstance(node.targets[0], ast.Name)}
    class LiteralAliases(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id not in LITERAL_ALIASES_0_1_44 | LITERAL_ALIASES_0_2_1 | LITERAL_ALIASES_0_2_11:
                return node
            return ast.parse(repr(ast.literal_eval(assignments[node.id])), mode="eval").body
    out = {}
    for name in names:
        if name in assignments:
            try:
                out[name] = ast.literal_eval(LiteralAliases().visit(copy.deepcopy(assignments[name])))
            except (ValueError, TypeError, KeyError):
                raise Incomplete(f"setup constant {name} is no longer literal") from None
    missing = set(names) - out.keys()
    if missing:
        raise Incomplete("missing setup constants: " + ", ".join(sorted(missing)))
    return out


# Stock v0.2.9, c62d5e3a: full same-module child_env/engine_args call closure, plus its platform gate.
SERVER_PINNED_PATH_0_2_9 = {
    "_dir_writable": "4f470c84155b0607b6757f928f805982be3b233687f0c543ae318f2438949c95",
    "_gpu_numbers": "1c2c4700ffe9a4e61aae0a2d40d80df3068ff8049c5ad537a1b965b94abca1bd",
    "child_env": "cfd3f69fa243301085281c8d240b78c42c3d3fa72c9e76e304a747478d2b34d1",
    "deepseek_slot_env": "8ec38d2289a479d13783029e8042af859fc24c95256322c12b430d40773b59d3",
    "drafting_card_class": "b232e8467f96873389f4be21384acd64eebaad56714e1b478ed79cbddb0c4514",
    "engine_args": "be1a65fa9475e9c6c0751f79735ef71e5ac5e09c607cfc61069923c3c41c8c1d",
    "gdn_stack_env": "288a6edfb2a15442aa8620d57e65057587ac6141c18548937e0b0d21fd627ea2",
    "gpu_all_off": "d5f076c7c3c72c4dbbbc9c76d2e22f2fa8369cd61db406dbd911233b95c95c26",
    "gpu_list": "080003b385e675fa1d97e5d6845ab186006efed737b3e4da2d3f20efe8a16f0f",
    "gpu_roles_active": "fee37430360bb16d019b535e843a098d381116266d7c1aa1d73c8732a70a54df",
    "gpu_speed_scores": "6110dd5085a05484467010e18229d08b926505836f60d9d58af3295e3a4f27a0",
    "gpu_vram_mib": "d72e3285b91db3066b3761a9153ca43abf5297d277e8ef26aa7b129633e238bb",
    "hip_auto_devices": "5ffd8a5d713d26a0ddba46a23920f50d5b042eeb79d3f02dd835f2d53dd01789",
    "hip_env_guard": "4b49a03407c42b15042845939493b3a59d78054a0aabb6242e83b1f3502b0877",
    "hip_gpu_archs": "3eaebe7a7501670633a69a587dd2a7746d551f6bfa2097439bec682d77df5af3",
    "hip_no_card_message": "204fbec615f90c11afc70c9282d2c46dbc7cc7ed58f2147855cd38e5aa4806d8",
    "hip_speed_scores": "a65a31b228eedbc355c25e4a65115a4c4c1366c6f0ac1d50b844b6099960d7e7",
    "hip_visible": "5e3d3696c7c48707d1d71664916c54d4ffa413429470adff51ec3ca64c250eac",
    "igpu_cards": "aa8762bdbf714e47329135ebe348b30fe6d6e33c2dea4b948e5b2dd64d4f7cd3",
    "layer_split_of": "40bf3c4d497c6e1e7f135f719d8635e607d034a37e7b2fb9bb7d0843186b15a0",
    "layer_split_value": "484345c5c999e792c93008ffd0a640580a81f6a6847372ab101c28cc0df50ce8",
    "learned_profile_args": "1ffd1e7fff4c1e3d64d87c5f204488ca95803f0f6d02b081b6cba481bb7d2fde",
    "ordered_gpus": "91e74fd398931937888b39f43c76aa83ee82c9a448adb7455060875e81e686fc",
    "parallel_args": "47f58c990dae95d9c317a98f23733f3b21811f54da9cfbe0b1989e34f6096f3e",
    "parallel_slots": "9ab9b6df1fec5846502ae97d65d20534d79e5ee47a89fda4162edce74bec4894",
    "parallel_stack_env": "0a5f58bdd13071dc45b2a89cf798b2670b2196d2f87d0d95ac6c17cfef65a81d",
    "parallel_stack_platform": "1ba6b721cc5fbeb72dd35732b0dac0f1e29aeb0902a37e4daae482625ac16328",
    "parse_hip_devices": "cae1828c77221ea6c0510d2a881704855ef0c5e372db536a3a905e7b0a2d12ff",
    "pick_hip_devices": "e3034b81bd75a1b6d462484ad0fdd02fe073340f100a3e9d2d1d8a6224af0615",
    "pool_cores_args": "0ee937f9554edf9ffdccb2a3099e0cf732791ffae589954009794a6e52872edd",
    "profile_shape": "743c10df94444e89d1a455e7648ada044c6aca640aa2d4ffa43a9130a8454268",
    "sh_stream_warning": "16acaa11e3ea94678350f4303c0ac7d20a78a8cb50f3b23d7785d05034454bdb",
}
# Stock v0.2.10, ffa80d73: recomputed complete closure, now including the Auto retry and drafting VRAM probe.
SERVER_PINNED_PATH_0_2_10 = SERVER_PINNED_PATH_0_2_9 | {
    "drafting_vram_mib": "1378b42405fbc2a24446652c7a8766741dad4294dd9f465ae9c422e06461bac4",
    "engine_args": "82950fc7872c93c6d9ec6fc1247ec6d69c3b14877311c413e00ba8fbb0861898",
    "hip_gpu_archs": "ee4b3a9f3ad10154b1646ff5e229b3cc929effce1f7c807dff7cecf0f754d593",
    "hip_speed_scores": "a0bc0b66509b644bf647e6de87c743978ca9f550589519fe1021a9bd12384e04",
    "mtp_retry_args": "1bf5d57a8dc8c1460afa0af874796eb6e5a4745a44a5ff43fca5727b87206e02",
    "parallel_args": "0c7fde5c4e4503e0bc02ff751a2d7831b18e0ff079e6710792d4e5aaced0907f",
}
# Stock v0.2.11 c3b3f503: the old closure is unchanged; Auto's no-drafter retry is a new root.
SERVER_PINNED_PATH_0_2_11 = SERVER_PINNED_PATH_0_2_10 | {
    "nodraft_retry_args": "a0f87b0aa45bcfa1e9734b3d4da4027736f614eaf316a9c036c4e3a86c0a0a3d",
}
# v0.2.13 d2f09647: Linux stack defaults moved to the engine; parallel_slots leaves this call closure.
SERVER_PINNED_PATH_0_2_13 = {
    name: digest for name, digest in SERVER_PINNED_PATH_0_2_11.items()
    if name not in {"parallel_stack_env", "parallel_stack_platform", "gdn_stack_env", "parallel_slots"}
} | {
    "child_env": "e7fd3b41f642e54d873a3d6314138a9286a75d79833a4000f4213f94c1248b5e",
    "engine_args": "9ad04e6e081fb20b66a9b6f15a3c7241bbf65ab0d3a487fa04af8e90eb6008d6",
}
SERVER_ENV_CONSTANTS = {"parallel_stack": "PARALLEL_STACK_ENV", "gdn_stack": "GDN_STACK_CUDA"}
SERVER_REVIEWS = {
    "0.2.9": {"roots": ("child_env", "engine_args", "parallel_stack_platform"),
              "functions": SERVER_PINNED_PATH_0_2_9, "imports": None, "modules": {}, "engine": None, "sources": {},
              "env_constants": SERVER_ENV_CONSTANTS},
    "0.2.10": {"roots": ("child_env", "engine_args", "parallel_stack_platform", "mtp_retry_args"),
               "functions": SERVER_PINNED_PATH_0_2_10,
               "env_constants": SERVER_ENV_CONSTANTS,
               "imports": "b3a207845da9c931bf60dd9eac96b393134c22152a205b06ac5a713b4a6e7d86",
               "modules": {
                   "drafting": ("strata_control/drafting.py", "4f717a60bf5eb72eb219024c1d4c7acddc2d499bcfcf142e32de54d28a4279fd"),
                   "vram_fit": ("strata_control/vram_fit.py", "01d6a4d92288fb92bee16ec19c94905328072251028ef02c190de3e374dc6ae2"),
                   "draft_layer": ("strata_control/draft_layer.py", "2dc95f87df38f38700273dfc67a1cdc9a01a9001048d701069d3b050528e8d17"),
               }, "engine": "0.1.56", "sources": {}},
    "0.2.11": {"roots": ("child_env", "engine_args", "parallel_stack_platform", "mtp_retry_args",
                         "nodraft_retry_args"),
               "functions": SERVER_PINNED_PATH_0_2_11,
               "env_constants": SERVER_ENV_CONSTANTS,
               "imports": "b3a207845da9c931bf60dd9eac96b393134c22152a205b06ac5a713b4a6e7d86",
               "engine": "0.1.57",
               "modules": {
                   "drafting": ("strata_control/drafting.py", "1e1f090324fe13fd4401771b945a13bd0e9d0240e4ae0168150ec3d7092bf81d"),
                   "vram_fit": ("strata_control/vram_fit.py", "82640f0265b95ea4e034b658be0af93c265f65bff36cd2434774034547929cac"),
                   "draft_layer": ("strata_control/draft_layer.py", "2dc95f87df38f38700273dfc67a1cdc9a01a9001048d701069d3b050528e8d17"),
               },
               "sources": {
                   "serve/nonblocking_out.py": "bfafefc76dc2a98bdeba9882a32db519514ab91652675d06d4b132c050ac0fe3",
                   "strata_control/runtime.py": "c4b7c9d4ce6835c833c3c4ae24fc6d39b4f7e39bc8816f8246ce06979ec15381",
                   "strata_control/paths.py": "18c3979b7ab17d40675c2f6e91a0a6b48203f24bfbd912f764cd4ba32e23702d",
               }},
    # Recomputed at v0.2.12 146df3c4: the closure and import bindings are unchanged.
    "0.2.12": {"roots": ("child_env", "engine_args", "parallel_stack_platform", "mtp_retry_args",
                         "nodraft_retry_args"),
               "functions": SERVER_PINNED_PATH_0_2_11,
               "env_constants": SERVER_ENV_CONSTANTS,
               "imports": "b3a207845da9c931bf60dd9eac96b393134c22152a205b06ac5a713b4a6e7d86",
               "engine": "0.1.58",
               "modules": {
                   "drafting": ("strata_control/drafting.py", "d6fb67b5d9e9f20138af2802f534c36cd6ed10e143e788bd5561b5264ba7d345"),
                   "vram_fit": ("strata_control/vram_fit.py", "82640f0265b95ea4e034b658be0af93c265f65bff36cd2434774034547929cac"),
                   "draft_layer": ("strata_control/draft_layer.py", "2dc95f87df38f38700273dfc67a1cdc9a01a9001048d701069d3b050528e8d17"),
               },
               "sources": {
                   "serve/nonblocking_out.py": "bfafefc76dc2a98bdeba9882a32db519514ab91652675d06d4b132c050ac0fe3",
                   "strata_control/runtime.py": "c4b7c9d4ce6835c833c3c4ae24fc6d39b4f7e39bc8816f8246ce06979ec15381",
                   "strata_control/paths.py": "18c3979b7ab17d40675c2f6e91a0a6b48203f24bfbd912f764cd4ba32e23702d",
               }},
    "0.2.13": {"roots": ("child_env", "engine_args", "mtp_retry_args", "nodraft_retry_args"),
               "functions": SERVER_PINNED_PATH_0_2_13,
               "imports": "b3a207845da9c931bf60dd9eac96b393134c22152a205b06ac5a713b4a6e7d86",
               "engine": "0.1.59", "env_constants": {},
               "engine_env_tables": {
                   "parallel_stack": ("src/core/arch_defaults.cpp", "parallel_stack_table"),
                   "gdn_stack": ("src/core/arch_defaults.cpp", "gdn_default_env_cuda"),
               },
               "modules": {
                   "drafting": ("strata_control/drafting.py", "0477270888872f80daeb14343e16e3cfca5cadb377a63e87213c4743d8364704"),
                   "vram_fit": ("strata_control/vram_fit.py", "82640f0265b95ea4e034b658be0af93c265f65bff36cd2434774034547929cac"),
                   "draft_layer": ("strata_control/draft_layer.py", "2dc95f87df38f38700273dfc67a1cdc9a01a9001048d701069d3b050528e8d17"),
               },
               "sources": {
                   "serve/nonblocking_out.py": "bfafefc76dc2a98bdeba9882a32db519514ab91652675d06d4b132c050ac0fe3",
                   "strata_control/runtime.py": "a0ed2a07001c57a51094f1254dd1d03fa457f052fcbde3cdcb48d7aaf4be42d5",
                   "strata_control/paths.py": "18c3979b7ab17d40675c2f6e91a0a6b48203f24bfbd912f764cd4ba32e23702d",
                   "strata_control/user_args.py": "625e4282ba491b97cd8073a9c687acc90023ecb115233cd123eb6a36b7b717ae",
                   "tools/strata_tokenizer.py": "6b21c50445e1f093ea3aed22e6dded803f2bef1172435de81992c52031cbfa36",
                   "serve/toolformat.py": "ef0a0d3f8d7f5afc7af0b2c4c7e3e93e687777cdb26169d9fb41d7aad5fd3ec2",
               }},
}


# v0.2.16: the Windows startup path is split over four modules. Pin the imported files as well
# as walking their callees; otherwise a table, alias or module-level default can drift unnoticed.
_previous_server = SERVER_REVIEWS["0.2.13"]
SERVER_REVIEWS["0.2.16"] = {
    "engine": "0.1.62", "roots": _previous_server["roots"], "env_constants": {},
    "parts": ("serve/server_parts/engines.py", "strata_control/childenv.py", "strata_control/gpu_roles.py"),
    # Complete the control-relative install/start identity with the remaining split server and
    # host-probe inputs. Unlike the callable closure, these files must be the exact stock blobs.
    "blobs": {
        "serve/frontend.py": "03f09f8a4e24fc11fe114182ec39d0f1f4136692",
        "serve/server_parts/__init__.py": "595ef5bc39bcf04fe774d78681791924a133113e",
        "serve/server_parts/anthropic_api.py": "10157abfd6f5bda5deedc63301cc5e6a26f8d6c1",
        "serve/server_parts/base.py": "9478a3ba45cd739d8032f0b796277bf566195b46",
        "serve/server_parts/core.py": "beb65d3e29c8556802b261e3289f8954786b4c4b",
        "serve/server_parts/end_tokens.py": "239bc3948e48810b62e680a399057bf7cdec2efc",
        "serve/server_parts/http_api.py": "999d478442eed7e94c1fb6c5b5e0e9a9c6e7ce3a",
        "serve/server_parts/openai_api.py": "af8c91ae0dc2b8dde9c8271fa5dc2849361130ab",
        "strata_control/sysinfo.py": "5da86e3883c326fb88f639edfdfd3cca97587155",
        "strata_control/targets.py": "8c67e65b835678333b1cf0b6105afcabf986d83c",
    },
    "functions": {k: v for k, v in _previous_server["functions"].items() if k != "deepseek_slot_env"} | {
        "_int_list": "c8cdef8997e5a10ec9da1791cf0b6305a2c4740bc02bd505d4fd6825f30ef389",
        "arena_env": "658ea4880b5e1459611337d23f37b4127f84838dfcea142d8668ae4cc513e93f",
        "child_env": "1c25d688c498ab7b079f1d4ecd636aa6cb0edd059971d119529c9f82ae9f394a",
        "developer_wants_backtrace": "b66c2931a53fc7e7df47ceb72319786d763b671b3c8623aeddf1f90cfb74a61c",
        "draft_costs_args": "1bb7feac7baf07496a9495c7ff3a95c66505f268798ef897c1c91aa5bd8b541f",
        "draft_costs_dir": "0c1e858ed08906a1be5beff37902731dc7c0bd11b640fea05f1a3a510ae1c978",
        "engine_args": "780839fb77abcf14bb324b5dac159beb7c04f312ad4e56d965107893d7b8ed2c",
        "engine_binary": "3ddf1862e6440a2e0456d834fcb317ebe57cafb7afaada8b3a6c88cd5eebb1d1",
        "engine_has_text": "94904dee7d3f6194e088d59fde2f6cb18954ca7ca855729d5af3e330310fce0c",
        "engine_order": "b1ffdb5b5f4ff18cccb1a434c93a7aed0cf6c19e39d716d293ab447ade570b8b",
        "gpu_speed_scores": "192d26e3b7af8384f359a6f509ef5491ee300b29af760173f8225070cfb7326d",
        "hip_auto_devices": "7c5f17064bb8a977dad46a42e7b0f4bf7559957a4096c7eb2f487c53af2af5b3",
        "ordered_gpus": "1d6355ee184816716d97f30fad8cd28983e7a52f40c556a2247a2d3fe4da8ef2",
        "own_path_context_warning": "5d3539cf2d26e04fa466890429f579ea9672be4a19c5fca9ae386480a73a33e0",
        "parallel_args": "7b2c1eb76d3aec52403202be3878fdcc4b6773759c8d6cfea73914aad5bcbfed",
        "parse_saved": "48a0735fef45b467ce1c9c6ac24417a3a5fc5534700a4d0d36156fbe4e7ee9b2",
        "pick_hip_devices": "a8a1ae6c0d5e7204797f0c1d0771b4d6ecc99f52f0c6badf2f1f12f08c25d39a",
        "quiet_crash_env": "b767c4ff4801aa9fd17bc19d5e356a8a898dd19e5acc53ce8f81ea2317f35191",
        "saved_roles": "d8d5d0b730f1b5a928d8c39f0880f2a1ef5c63e999f2c5afea689d4262db67f1",
        "speed_stage_order": "b671a70e0eb4900ca8ad3cc56f3bb6566ce3e1e9ffadde7396a220f036185385",
    },
    "imports": "9400f7b617f0f0455dacdf3f7262c4a1721ba1c47c253c2e1763d1def7a3deca",
    "engine_env_tables": _previous_server["engine_env_tables"] | {"sm86_table": ("src/core/nv_defaults.cpp", "sm86")},
    "modules": _previous_server["modules"] | {
        "drafting": ("strata_control/drafting.py", "300b11b6f30a5b1cb63c8f5a20f95014102de8e072cb4024b26ed61ce7ae2e52"),
        "vram_fit": ("strata_control/vram_fit.py", "84d481c2ff29ad5b1d9368b992307dd31a9e39c9b5f33641e5b8ac631920fa86"),
        "gpu_roles": ("strata_control/gpu_roles.py", "7bf1a2cfb64de9ac6409fb6ba4a7f8b1373277a0f3c9b4ca62b24f20177d5306"),
    },
    "sources": _previous_server["sources"] | {
        "serve/server_parts/engines.py": "91f5db66a45f7b0ef93d170b0060bb5c3f59485165a24580d377c32dc6386faa",
        "strata_control/childenv.py": "0ba1a101d27e160dd7af94a4ce04e486151270038cccadb0c5c056cfb6fd73b0",
        "strata_control/runtime.py": "9afd0f59e75893729fad6a15ee1fdf1130ee9a3ca6f18df2e8e81b20d82933a9",
        "strata_control/retired.py": "b4bcc3e8f2d0efaedbcef49dcc41eab2960940dc6c974982cd92aafcb0adc4ca",
        "tools/strata_tokenizer.py": "6e81aa59f7023f3ecd80028e84341d83331ed13f1baff3642a90371613c541fc",
    },
}
_terminal_server = SERVER_REVIEWS["0.2.16"]
_terminal_server["files"] = tuple(sorted({"serve/server.py", *_terminal_server["sources"], *_terminal_server["blobs"],
                                          *dict(_terminal_server["modules"].values())}))

# v0.2.22: keep the four roots, review the new cache/env callees and bind the additional start identity sources.
SM86_HEADER = "include/strata/core/nv_defaults.hpp"
_terminal_server_0_2_22 = SERVER_REVIEWS["0.2.22"] = {
    **_terminal_server,
    "engine": "0.1.69",
    "functions": _terminal_server["functions"] | {
        "_configured_pool_workers": "4cfc0e58f14474c196731b41e30ff7e684c340a6dfd5b2a7690045df77b13861",
        "child_env": "a1ddbb85747f42baa5553dff21f1c5db977e5b503078988ad374e863dc01a077",
        "conversation_cache_budget_args": "28a73222b0127f31acc9609bafda9d2597c6c68328739327a65666ae3b516f8b",
        "conversation_cache_min_tokens_args": "028c6a074d7efee47e5af3cad224f3eabd552dc36774c21127cc450861fd7456",
        "engine_args": "f98778adb3abc9f648b51f12812e11767e4925fe58ddc2da88080d8fcd6cebee",
        "mtp_retry_args": "7c942f287e17a66adf870f6b452cc25842ab01f998635bc7ccfc2e8a7b94561e",
        "nodraft_retry_args": "9780e3d8dadc736205cd5afd72b9a242772f299694f7b85154ba298196d3a333",
        "ordered_gpus": "08e8b93e7bac0168db7956753de62f67dda0d7100afcfa6bfa4c1d0a3ff67fca",
        "parallel_args": "58ddc58b6a6b389ab747114a2d9d4d94e297e6021942ac8f609a078ada5ea145",
        "pre26_metal_defaults": "e9eff1eb181981c2f438e9d13923a1fd4efb25fe5e0f9280e950c6575bb99e1a",
    },
    "imports": "e89677688b596b7a5b56c86f86ea9c3a5529343f02ff8e4dfc830225a26f5ce9",
    "modules": _terminal_server["modules"] | {
        "drafting": ("strata_control/drafting.py", "b94e002fc122d447f6d96e33659cbee5a45a2d6d7169b6a03b80d9d36130b17c"),
        "gpu_roles": ("strata_control/gpu_roles.py", "febb7a0c5fd75bda4a3f9e899ed4c1c28621974cb74b776c1a0cc88fc25fc112"),
        "appendlog": ("serve/appendlog.py", "5a823f1768f27bd00ae9b32a2f34831c8059b45c856b4043e20b422ebe1148e2"),
        "hy4_kind": ("serve/hy4_kind.py", "8328b21d50a569ba8b83164d4effe15d8dfbeca0bf2a980e52f4ab42d0c17074"),
        "hy4_dialect": ("serve/hy4_dialect.py", "acc60bef062bb97fc47327a6dac21cef47e196d9668ac9bed9cc7d9a4585b812"),
        "inkling_kind": ("serve/inkling_kind.py", "56a9cd818b4f2120eb232443ee54d3b413e6288dccf3e8e8b79260b15e56fc63"),
        "inkling_dialect": ("serve/inkling_dialect.py", "5362cba3e32010b99325ea94985f364bbfa767d7c026c6287aef52aed8bb1aad"),
        "speed_switches": ("strata_control/speed_switches.py", "190d8f4ccdd6f16a0ae3a21ba616c741c596c79e094b17ce4f1e3455a3f51e34"),
        "conversation_cache_size": ("strata_control/conversation_cache_size.py", "5647c972933dcdc918a1e9d04650dae2c2bbb66f2d5fadee5b75897324ed7f5a"),
        "split_engine": ("strata_control/split_engine.py", "7ddcb0184f32bf375482a84999c0d4d2ae0612f1292d957a63078821050cf259"),
        "cgroup_memory": ("strata_control/cgroup_memory.py", "9d58d144c1cca0b16450381e9eed2b4f92232f28167b70d31fc9502e3f478842"),
    },
    "sources": _terminal_server["sources"] | {
        "serve/server_parts/engines.py": "c2dd324d9de93faaee48b41a9fba49bbc1d7ea17235472875a7d3af2abc7dbf5",
        "serve/toolformat.py": "e9580b3b9c759c2c5c8b58f06032f34672bb4c759aaccf9d9cab888ae7334457",
        "strata_control/paths.py": "f3c4de11a1640533be536e2320a5a4daa8d87684d63c798a926e4c0d5960ff03",
        "strata_control/runtime.py": "57aca9daa508e8cca0199daeeff4360fd06efc346b5fab9ac305890ad985e35f",
        "tools/strata_tokenizer.py": "6934031a9023b05a405ddb84f9c65967639e6d821a3fce6c5b53be493236f813",
    },
    "blobs": _terminal_server["blobs"] | {
        "serve/frontend.py": "13cb445427fd644d67e3bbbc29d3917d7af2d337",
        "serve/server_parts/base.py": "9c4a1c7c3af99d839a67fe5917a7ad54fac20d2c",
        "serve/server_parts/http_api.py": "806777a3ccfb62e065914cb9d3209241a13dfe95",
        "serve/server_parts/openai_api.py": "961b71a641579481c873347b1b34e7f613e923a2",
    },
}
_terminal_server_0_2_22["files"] = tuple(sorted({
    "serve/server.py", *_terminal_server_0_2_22["sources"], *_terminal_server_0_2_22["blobs"],
    *dict(_terminal_server_0_2_22["modules"].values()),
}))

# v0.2.23: the own-path warning adds two lazy imports. Bind the top-level reader import as well.
_terminal_server_0_2_23 = SERVER_REVIEWS["0.2.23"] = {
    **_terminal_server_0_2_22,
    "engine": "0.1.70",
    "functions": _terminal_server_0_2_22["functions"] | {
        "own_path_context_warning": "d90fb926056942fb28d3279e69550188659d12e94be4273fce1e8ad669a43964",
    },
    "imports": "5b4d8575d7bb78e5bf8dd8c9c95517bc8aa6262c15c4f2e14f6295997e02cef5",
    "modules": _terminal_server_0_2_22["modules"] | {
        "inkling_kind": ("serve/inkling_kind.py", "c3703130c199f95611c53142b947adc38b7a6f85771cc77b6d498164e47b1119"),
        "inkling_dialect": ("serve/inkling_dialect.py", "a5f359b1f527f56d03bcf8784220169aedf534c06460213c4d818ad2ee351504"),
        "speed_switches": ("strata_control/speed_switches.py", "f803a3339ffff846c2b243eca0ce16beda1a3c7f06bfdcd4ef9ec4b0bcdbdfe8"),
        "vision_reader": ("strata_control/vision_reader.py", "4730c6699fbf61d207c6b41d47634b6bd511d228e1ad839cc1cb6901bfb9578e"),
    },
    "sources": _terminal_server_0_2_22["sources"] | {
        "serve/server_parts/engines.py": "c21c84a93fd5af98d9cedb9f2a72a9ba6e2db039407c085f1e0a2d2fc4c04939",
        "strata_control/custom_models.py": "f06688fbcd6f3f078220a87a31760cddde5d0915fcb98916478ea19c5b38b485",
        "strata_control/own_path_fit.py": "fcfcec8a8374c840bb8e3ce631756c5db32abd44ec3ae2bb2211465508756c20",
    },
}
_terminal_server_0_2_23["files"] = tuple(sorted({
    "serve/server.py", *_terminal_server_0_2_23["sources"], *_terminal_server_0_2_23["blobs"],
    *dict(_terminal_server_0_2_23["modules"].values()),
}))

# v0.2.27: the new family branches are not selected on Flash-Next. Bind both optional argv additions.
_terminal_server_0_2_27 = SERVER_REVIEWS["0.2.27"] = {
    **_terminal_server_0_2_23,
    "engine": "0.1.73",
    "roots": _terminal_server_0_2_23["roots"] + ("loop_think_id_args", "effort_end_args"),
    "functions": _terminal_server_0_2_23["functions"] | {
        "effort_end_args": "13275a586fa7acb63e0c8a943dfc8f6377da172c82a92044ff7cc4a78e40cee9",
        "engine_args": "ac3515038300a066ae931b1aab351eb1915aad33b6c13dfdfb85d0233dc1717b",
        "loop_think_id_args": "5edc24a7347afad0aae0a811ae9448bf4d30322b1df723fea3fc83f8f9d3d63a",
        "mtp_retry_args": "23b2d51eda15f1b93c20b0f492ce20bf3d6162db2ade5e9af5b99348e445b48f",
        "nodraft_retry_args": "2e23ffc6609e08e049b108cec3abe6614ba031b54b0741e9586c88146658b9af",
        "pre26_metal_defaults": "2f6bd4c864d75bfe8c117d6417b335551bfb8d9ffbfd5b84ad9d530beac9cd4e",
    },
    "imports": "7850a72d9c5e4404be4614f90d4ab10b647255ed5dc5d5f1f9ee15ece06746ed",
    "modules": _terminal_server_0_2_23["modules"] | {
        "drafting": ("strata_control/drafting.py", "3c0705c8995d7880f7c926aa524b5bcc0d1e8d23e3f95beb113cdff01a33e827"),
        "engine_component": ("strata_control/engine_component.py", "5e54e23e5d0e911485d5d53dd49e43556dce5f3eb8a14dc1119803584eb9dc7b"),
        "inkling_kind": ("serve/inkling_kind.py", "84b8bc6dbb0b2e96cccc1f6c22af4741bdda19a354e58931c81987ee37ce128a"),
        "inkling_dialect": ("serve/inkling_dialect.py", "b9e6407eae769c22a7d1b80c5a2f2c2146fbcaf6763511ee6940da355d538064"),
        "ling32_kind": ("serve/ling32_kind.py", "5fb2736da99c9be3ffd3175463a63d713c9898767a28e352b8f4cca1cdcb199f"),
        "qwen4_kind": ("serve/qwen4_kind.py", "3f1a2fb2e30ec3b930211dc993750c0d5a7599309d277309eae5d76192b79123"),
        "speed_switches": ("strata_control/speed_switches.py", "156752522a854eb11241f17a49f7d2dcfbdbe4783a29bb94769c6c81dde22d56"),
    },
    "sources": _terminal_server_0_2_23["sources"] | {
        "serve/hy4_flash_pictures.py": "fe44ab4792ec8f736a27da081123605f49238177dabc141068fe93cec05125b2",
        "serve/ling32_dialect.py": "5c1191240af169fa6b09f8b7669af1ea0a8b23cee9f47035dfe59f428be7d345",
        "serve/qwen4_dialect.py": "eb7dd0b0dbf12bcc564a3978c8492b263aff2297807b5176da6be66ea25b423e",
        "serve/server_parts/engines.py": "4ef9f5aad7d31b3c9e0982789e1c76d8d49cf0fd17584a075c9583e6a081bf36",
        "serve/toolformat.py": "f23a9848d2776e1038ef142d9fc02cb8f12e084647a5e4a0e23f59823a98cca5",
        "strata_control/custom_models.py": "dc970a952ed429c67c9669ef7534725b2da57792318c8cfc481619040f8b2a8c",
        "strata_control/ling32_family.py": "2317b309d4e9e2a5eb32bb3314a8c7975b5f9fab3151e2c92b4a4b84ea493ad4",
        "strata_control/ling32_fit.py": "c29ed8c0a7aad20295f1c4963cb1c4b4db10a7b697b3d10c04aadfac153b73fa",
        "strata_control/retired.py": "62dafca7d0158b7cdc4041c79ce3b70db66f4e38e6158dce71812ceff7935c5d",
        "strata_control/runtime.py": "54f537d963356a09f5c3bf620e5228bd6525b49153d1564a6f54c92e1772fac7",
        "strata_control/user_args.py": USER_ARGS_0_2_27,
        "tools/strata_tokenizer.py": "72b57931106bf620a067be83ee0bc87a3104924b5d2cabbd1acee175e34b0fe3",
    },
    "blobs": _terminal_server_0_2_23["blobs"] | {
        "serve/frontend.py": "16365ec9bb4d8db8b5bf9cd5c59e0798ccd22ba2",
        "serve/server_parts/core.py": "aef8cb967649750b1ff00ef23be3b248f155ea7f",
        "serve/server_parts/http_api.py": "47e141f75d23faf39bb9aca8205c2069dd2d146b",
        "strata_control/targets.py": "c6a2f868e45fe28baffed22fb2bfdf6fc52cd33b",
    },
}
_terminal_server_0_2_27["files"] = tuple(sorted({
    "serve/server.py", *_terminal_server_0_2_27["sources"], *_terminal_server_0_2_27["blobs"],
    *dict(_terminal_server_0_2_27["modules"].values()),
}))


def _review_matches(review, functions, tree, module_digests):
    if not all(len(functions.get(name, [])) == 1 and reviewed_hash(functions[name][0]) == digest
               for name, digest in review["functions"].items()):
        return False
    sources = dict(review["modules"].values()) | review["sources"]
    # An older checkout need not contain files pinned only by a later review.
    if sources and (module_digests is None or any(module_digests.get(path) != digest for path, digest in sources.items())):
        return False
    closure, pending = set(), list(review["roots"])
    while pending:
        name = pending.pop()
        if name in closure:
            continue
        if len(functions.get(name, [])) != 1:
            return False
        closure.add(name)
        for node in ast.walk(functions[name][0]):
            if not isinstance(node, ast.Call):
                continue
            call = node.func
            callee = (call.id if isinstance(call, ast.Name) else
                      call.attr if isinstance(call, ast.Attribute) and isinstance(call.value, ast.Name)
                      and (call.value.id == "self" or review.get("parts") and call.value.id == "gpu_roles") else None)
            if callee in functions:
                pending.append(callee)
    if closure != set(review["functions"]):
        return False
    if review["imports"] is not None:
        part_modules = {path.removesuffix(".py").replace("/", ".") for path in review.get("parts", ())}
        imports = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.Try))
                   and (getattr(n, "module", None) in part_modules or any(isinstance(alias, ast.alias)
                        and (alias.asname or alias.name.rsplit(".", 1)[-1]) in review["modules"]
                        for alias in ast.walk(n)))]
        if reviewed_hash(ast.Module(body=imports, type_ignores=[])) != review["imports"]:
            return False
        if review.get("parts") and [reviewed_hash(n) for n in tree.body if assigned(n, "DRAFT_COSTS_DEFAULT")] != [
                "2a44992e05e71d75d26ce6172326ad31d7810cf840804de9145d9c48b09f03b5"]:
            return False
    return True


def _engine_env_literals(source, function):
    """Read one stock C++ table's literal return, not arbitrary C++ expressions or duplicate keys."""
    if function == "sm86":
        source = re.sub(r"//[^\n]*", "", source)
        bodies = re.findall(r"\bnv_default_env\(int major, int minor, bool defaults026\)\s*\{(.*?)^\}",
                            source, re.M | re.S)
        if len(bodies) != 1:
            raise Incomplete("stock engine sm_86 table moved; review required")
        returns = re.findall(r'if\s*\(mj == 8 && mn == 6\)\s*\{\s*if \(off\("STRATA_SM86_PERF"\)\) return t;'
                             r'\s*t = (\{.*?\});\s*\} else if', bodies[0], re.S)
    else:
        bodies = re.findall(r"\b" + re.escape(function) + r"\([^)]*\)\s*\{(.*?)^\}", source, re.M | re.S)
        if len(bodies) != 1:
            raise Incomplete("stock engine environment table moved; review required")
        returns = [r for r in re.findall(r"\breturn\s*(\{.*?\});", bodies[0], re.S)
                   if re.sub(r"\s", "", r) != "{}"]
    pair = r'\{\s*"(STRATA_[A-Z0-9_]+)"\s*,\s*"([^"]+)"\s*\}'
    if len(returns) != 1 or not re.fullmatch(r"\{\s*(?:" + pair + r"\s*,?\s*)+\}", returns[0]):
        raise Incomplete("stock engine environment table is not literal; review required")
    pairs = re.findall(pair, returns[0])
    if len(dict(pairs)) != len(pairs):
        raise Incomplete("stock engine environment table has duplicate keys; review required")
    return dict(pairs)


# The 0.1.69 NVIDIA table is a literal initializer followed by two mutually exclusive pushes.
SM86_TAIL_0_1_69 = "b13c09cd21ecd6b955a5d21550ae0a73c039f276db187f8ccf116d4bd9d79647"
ADAPT_FETCH_DEFAULT_CARD_0_1_69 = "3e7871a091426e9cd7e37cef701c7d66ab93d770c59f048080a93c6945f8c9f0"
SM86_Q4_OPT_BODY_0_1_73 = "7fdec8bb65d690bba139ecfee71f26761c806e9bfdc8899bc89519dfa1ca586b"
_CPP_REVIEW_TOKENS = re.compile(
    r"""(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'"""
    r"""|\w+|&&|\|\||::|<<|==|!=|<=|>=|\S""")


def _cpp_review_tokens(source):
    return tuple(m[0] for m in _CPP_REVIEW_TOKENS.finditer(source) if m["comment"] is None)


def _cpp_block_end(tokens, start, opening="{", closing="}"):
    depth = 0
    if tokens[start:start + 1] == (opening,):
        for i in range(start, len(tokens)):
            depth += (tokens[i] == opening) - (tokens[i] == closing)
            if depth == 0:
                return i + 1
    raise Incomplete("stock sm_86 table has an unreviewed brace body")


def _cpp_body(tokens, declaration):
    sig = _cpp_review_tokens(declaration) + ("{",)
    opens = [i + len(sig) - 1 for i, tok in enumerate(tokens)
             if tok == sig[0] and tokens[i:i + len(sig)] == sig]
    if len(opens) != 1:
        raise Incomplete(f"stock engine overload {declaration} moved; review required")
    start = opens[0]
    return tokens[start + 1:_cpp_block_end(tokens, start) - 1]


def _sm86_table_0_1_69(source, header, card_vram_mib, *, skip_q4_opt=False):
    """Project only stock sm_86 defaults for cards above the reviewed VRAM boundary."""
    tokens = _cpp_review_tokens(source)
    args = "nv_default_env(int major, int minor, bool defaults026"
    message = "stock engine sm_86 table changed; review required"
    if (_cpp_body(tokens, args + ")") != _cpp_review_tokens("return nv_default_env(major, minor, defaults026, 0);")
            or _cpp_body(tokens, "bool off(const char* name)") != _cpp_review_tokens(
                "const char* v = std::getenv(name); return v != nullptr && v[0] == '0';")):
        raise Incomplete(message)
    adapt = _cpp_body(tokens, "bool adapt_fetch_default_card(int major, int minor, uint64_t vram_bytes)")
    if sha256_bytes(" ".join(adapt).encode()) != ADAPT_FETCH_DEFAULT_CARD_0_1_69:
        raise Incomplete(message)
    header = " ".join(_cpp_review_tokens(header))
    for name, literal in (("kAdaptFetchMaxVramBytes", "16ull"), ("kAdaptFetchLowVramBytes", "13ull")):
        if re.findall(rf"\bconstexpr uint64_t {name} = ([^;]+) ;", header) != [f"{literal} << 30"]:
            raise Incomplete(message)
    if SM86_VERIFY_HITS_MIN_VRAM_MIB != 16 * 1024:
        raise Incomplete("stock sm_86 VRAM boundary differs from the reviewed profile rule")
    if type(card_vram_mib) is not int or card_vram_mib <= SM86_VERIFY_HITS_MIN_VRAM_MIB:
        raise Incomplete("sm86_table 0.1.69 is reviewed only for cards over 16 GiB")
    body = _cpp_body(tokens, args + ", uint64_t main_vram_bytes)")
    prefix = _cpp_review_tokens(
        "std::vector<std::pair<std::string, std::string>> t; const int cc = strata::cc_of(major, minor); "
        "const int mj = cc / 10, mn = cc % 10; if (mj == 8 && mn == 6)")
    if body[:len(prefix)] != prefix:
        raise Incomplete(message)
    after = _cpp_block_end(body, len(prefix))
    branch = body[len(prefix) + 1:after - 1]
    # The other card classes may have their own bodies, but nothing can alter t afterwards.
    while body[after:after + 2] == ("else", "if"):
        test_end = _cpp_block_end(body, after + 2, "(", ")")
        after = _cpp_block_end(body, test_end)
    first = _cpp_review_tokens('if (off("STRATA_SM86_PERF")) return t; t =')
    if branch[:len(first)] != first or body[after:] != ("return", "t", ";"):
        raise Incomplete(message)
    after = _cpp_block_end(branch, len(first))
    tail = branch[after + 1:]
    if skip_q4_opt:
        # At the start of this tail, stock's q4_lite-only pushes precede the unchanged CUDA VRAM rules.
        if tail[:3] != ("#", "ifdef", "STRATA_Q4_OPT") or tail.count("#") != 2:
            raise Incomplete(message)
        close = tail.index("#", 3)
        if (tail[close:close + 2] != ("#", "endif")
                or sha256_bytes(" ".join(tail[3:close]).encode()) != SM86_Q4_OPT_BODY_0_1_73):
            raise Incomplete(message)
        tail = tail[close + 2:]
    tail = " ".join(tail)
    if branch[after:after + 1] != (";",) or sha256_bytes(tail.encode()) != SM86_TAIL_0_1_69:
        raise Incomplete(message)
    initializer = " ".join(branch[len(first) + 1:after - 1])
    pair = r'\{ "(STRATA_[A-Z0-9_]+)" , "([0-9]+)" \}'
    if not re.fullmatch(rf"{pair}(?: , {pair})* ,?", initializer):
        raise Incomplete(message)
    pairs = re.findall(pair, initializer)
    table = dict(pairs)
    if len(pairs) != 17 or len(table) != 17 or {"STRATA_ADAPT_NOWAIT", "STRATA_ADAPT_FETCH"} & table.keys():
        raise Incomplete(message)
    # With >16 GiB neither adapt-fetch limit can match; the admitted tail appends its second pair.
    name, value = re.findall(pair, tail)[1]
    if name in table:
        raise Incomplete(message)
    table[name] = value
    return table


def _sm86_table_0_1_73(source, header, card_vram_mib):
    return _sm86_table_0_1_69(source, header, card_vram_mib, skip_q4_opt=True)


SM86_EXTRACTORS = {
    "0.2.16": lambda source, _header, _vram: _engine_env_literals(source, "sm86"),
    "0.2.22": _sm86_table_0_1_69,
    "0.2.23": _sm86_table_0_1_69,
    "0.2.27": _sm86_table_0_1_73,
}


def _check_engine_env_table(key, group, expected, engine_sources, sm86_vram_mib):
    path, function = SERVER_REVIEWS[key]["engine_env_tables"][group]
    source = engine_sources.get(path, "")
    if function == "sm86":
        extractor = SM86_EXTRACTORS.get(key)
        if extractor is None:
            raise Incomplete("stock engine sm_86 table has no reviewed extractor")
        table = extractor(source, engine_sources.get(SM86_HEADER, ""), sm86_vram_mib)
    else:
        table = _engine_env_literals(source, function)
    if table != expected:
        raise Incomplete("stock engine environment table differs from the reviewed profile group")


def _review_stock_start_constants(server, child_env, inputs):
    """Cross-check what lifecycle derives or bounds; neither stock imports nor host probes run."""
    checks = (
        (inputs.get("strata_control/speed_switches.py"), "ENGINE_START_DEFAULTS", STOCK_START_ENV_DEFAULTS),
        (server, "CONVERSATION_CACHE_MIN_TOKENS_DEFAULT", int(CONVERSATION_CACHE_MIN_TOKENS)),
        *((inputs.get("strata_control/conversation_cache_size.py"), name, CONVERSATION_CACHE_AUTO[key])
          for name, key in (("ENGINE_AUTO_CAP_MIB", "floor_mib"), ("CEILING_MIB", "cap_mib"),
                            ("STEP_MIB", "step_mib"), ("SHARE_OF_TOTAL", "ram_share"))),
    )
    for tree, name, expected in checks:
        nodes = [] if tree is None else [n for n in tree.body if assigned(n, name) or (
            isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.target.id == name)]
        try:
            actual = ast.literal_eval(nodes[0].value) if len(nodes) == 1 else None
        except (TypeError, ValueError, SyntaxError):
            actual = None
        if type(actual) is not type(expected) or actual != expected:
            raise Incomplete(f"stock start constant {name} differs from the reviewed profile rule")
    pool_write = ast.dump(ast.parse(f"env[{STOCK_START_POOL_ENV!r}] = str(pw)").body[0])
    if not any(isinstance(n, ast.Assign) and ast.dump(n) == pool_write for n in ast.walk(child_env)):
        raise Incomplete("stock start pool-worker environment name differs from the reviewed profile rule")


def server_pinned_path_review(server_source, groups, *, module_digests=None, engine_sources=None, parts=None,
                              start_inputs=None, sm86_vram_mib=24 * 1024):
    """Match the stock closure and import bindings; callers hash cross-module sources read at the pinned commit."""
    message = "stock server engine environment/argv path changed; review required"
    try:
        tree = ast.parse(server_source)
        functions = {}
        for node in (n for module in (tree, *(parts or {}).values()) for n in module.body):
            if isinstance(node, ast.FunctionDef):
                functions.setdefault(node.name, []).append(node)
        matches = [key for key, review in SERVER_REVIEWS.items()
                   if _review_matches(review, functions, tree, module_digests)]
        if len(matches) != 1:
            raise Incomplete(message)
        key = matches[0]
        review = SERVER_REVIEWS[key]
        values = engine_env_group_values(review["engine"] or "0.1.55")
        table_groups = review["engine_env_tables"].keys() if review.get("parts") else ()
        for group in set(groups).union(table_groups):
            if group not in values:
                raise Incomplete(message)
            if group in review["env_constants"]:
                name = review["env_constants"][group]
                if literal_constants(server_source, (name,))[name] != values[group]:
                    raise Incomplete(message)
            if group in review.get("engine_env_tables", {}):
                _check_engine_env_table(key, group, values[group], engine_sources or {}, sm86_vram_mib)
    except (SyntaxError, ValueError, TypeError, KeyError):
        raise Incomplete(message) from None
    if release_version(key) >= (0, 2, 22):
        _review_stock_start_constants(tree, functions["child_env"][0], start_inputs or {})
    return key


def source_server_review(src, commit, engine_version, groups, *, strata_tag="", sm86_vram_mib=24 * 1024):
    """Review every 0.1.56+ candidate, including the no-env 131K lane; retain the older opt-in boundary."""
    version = release_version(engine_version)
    start_path = version is not None and version >= START_PATH_REVIEW_SINCE
    if not start_path and not groups:
        return None
    modules, parts, start_inputs = {}, {}, {}
    stock_start = version is not None and version >= STOCK_START_SINCE
    if start_path:
        known = SERVER_REVIEWS.get(strata_tag.removeprefix("v"))
        candidates = [review for review in SERVER_REVIEWS.values()
                      if bool(review.get("parts")) == has_terminal_layout(strata_tag)]
        paths = {path for review in ([known] if known else candidates)
                 for path in dict(review["modules"].values()) | review["sources"]}
        required = {path for review in ([known] if known else candidates) if known or review["engine"] == engine_version
                    for path in dict(review["modules"].values()) | review["sources"]}
        part_paths = {path for review in candidates for path in review.get("parts", ())}
        for path in sorted(paths):
            actual = stock_relpath(strata_tag, path)
            source = git_blob(src, commit, actual)
            if source is None:
                if path in required:
                    raise Incomplete(f"local Strata revision or source file unavailable: {commit}:{actual}")
                continue
            tree = ast.parse(source)
            modules[path] = reviewed_hash(tree)
            if path in part_paths:
                parts[path] = tree
            if stock_start and path in {"strata_control/speed_switches.py", "strata_control/conversation_cache_size.py"}:
                start_inputs[path] = tree
    engine_paths = {path for review in SERVER_REVIEWS.values() if review["engine"] == engine_version
                    for group, (path, _) in review.get("engine_env_tables", {}).items() if review.get("parts") or group in groups}
    if stock_start:
        engine_paths.add(SM86_HEADER)
    engine_sources = {path: stock_file(src, commit, strata_tag, path) for path in sorted(engine_paths)}
    key = server_pinned_path_review(stock_file(src, commit, strata_tag, "serve/server.py"), groups,
                                    module_digests=modules, engine_sources=engine_sources, parts=parts,
                                    start_inputs=start_inputs, sm86_vram_mib=sm86_vram_mib)
    if start_path and SERVER_REVIEWS[key]["engine"] != engine_version:
        raise Incomplete(f"stock server review {key} is for engine {SERVER_REVIEWS[key]['engine']}, not {engine_version}")
    for path, digest in SERVER_REVIEWS[key].get("blobs", {}).items():
        spec = f"{commit}:{stock_relpath(strata_tag, path)}"
        if git(src, "rev-parse", spec).strip() != digest:
            raise Incomplete(f"stock start-path input changed: {spec}")
    return key


def assigned(node, name):
    return (isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name)


def pure_exec(nodes, namespace):
    """Fail closed before executing only setup's arithmetic/config assembly, never its main or imports.

    This intentionally small vocabulary needs review when stock setup changes. There is no filesystem,
    network, subprocess or import primitive in the resulting namespace.
    """
    # v0.1.40.2: gfx_arch_is is a pure arch-string comparison reached only on the HIP lane, like hipblaslt_table; this
    # planner fixes hip=False, so neither is loaded or executed.
    named_calls = {"str", "float", "int", "round", "len", "max", "min", "ValueError", "ok", "warn", "is_wsl", "hf",
                   "low_ram_gpu_gb", "low_ram_needed", "low_ram_resident", "ctx_ram_need", "resolve_rope",
                   "derived_factor", "resident_budget_gib", "budget_choice", "hipblaslt_table", "gfx_arch_is",
                   "small_card_note", "desktop_reserve_note", "linux_desktop", "say", "cpu_cores",
                   "hybrid_pool_workers", "recommend_pool_workers", "model_file", "model_shards",
                   "recommend_remote_expert_opt", "isinstance", "rotational_disk", "kv_streaming_ram_gb",
                   "two_socket_note", "compute_mode_warning", "unsloth_default_env"}
    for node in nodes:
        digest = reviewed_hash(node)
        fixed_advisory_probe = digest in FIXED_ADVISORY_PROBES_0_1_40_1
        fixed_compute_mode_probe = digest in FIXED_ADVISORY_PROBES_0_1_41
        fixed_platform_probe = digest in FIXED_PLATFORM_PROBES_0_2_8
        for sub in ast.walk(node):
            if isinstance(sub, (ast.For, ast.comprehension)) and not (
                    fixed_compute_mode_probe or (isinstance(sub, ast.For) and isinstance(sub.iter, ast.Call)
                    and isinstance(sub.iter.func, ast.Name)
                    and sub.iter.func.id in {"small_card_note", "desktop_reserve_note", "two_socket_note"})):
                raise Incomplete("stock setup planning loop is unreviewed; review required")
            if isinstance(sub, (ast.Import, ast.ImportFrom, ast.With, ast.While, ast.Try, ast.Global,
                                ast.Nonlocal, ast.Delete, ast.Lambda)):
                raise Incomplete("stock setup planning block now performs non-planning work; review required")
            if isinstance(sub, ast.Attribute) and sub.attr.startswith("_"):
                raise Incomplete("unsupported private attribute in stock planning")
            if isinstance(sub, ast.Attribute) and sub.attr == "environ":
                raise Incomplete("stock setup planning reads the ambient environment; review required")
            if isinstance(sub, ast.Call):
                safe = ((isinstance(sub.func, ast.Name) and (sub.func.id in named_calls
                         or (fixed_advisory_probe and sub.func.id in {"gpu_drives_display", "cpu_sockets"})
                         or (fixed_compute_mode_probe and sub.func.id == "gpu_compute_mode")
                         or (fixed_platform_probe and sub.func.id == "is_gb10")))
                        or (isinstance(sub.func, ast.Attribute) and sub.func.attr in
                            ("get", "lower", "setdefault", "cpu_count", "ceil", "index", "append", "join",
                             "format", "remove", "startswith")))
                if not safe:
                    raise Incomplete("new call in stock setup planning; review required")
    module = ast.Module(body=nodes, type_ignores=[])
    exec(compile(module, "<stock-setup-planning>", "exec", flags=__import__("__future__").annotations.compiler_flag),
         namespace)


def planning_cards(tree, ns, inventory, selection, roles=None):
    """Validate sanitized facts and execute only stock's reviewed NVIDIA split selection. `roles` ({index: "main" or
    "helper"}, stock --gpu-roles) replaces `selection`: stock orders the Helpers by card number, then the Main card."""
    if not isinstance(inventory, list) or len(inventory) < 2:
        raise Incomplete("multi-GPU planning requires an inventory of at least two cards")
    fields = {"index", "name", "arch", "vram_mib", "pci_bus_id", "display_attached"}
    indices, buses, cards = set(), set(), []
    for card in inventory:
        if (not isinstance(card, dict) or set(card) != fields
                or type(card.get("index")) is not int or card["index"] < 0
                or not isinstance(card.get("name"), str)
                or not re.fullmatch(r"NVIDIA [ -~]+", card["name"])
                or not isinstance(card.get("arch"), str) or not re.fullmatch(r"[1-9][0-9]{1,2}", card["arch"])
                or int(card["arch"]) < 75
                or type(card.get("vram_mib")) is not int or card["vram_mib"] <= 0
                or not isinstance(card.get("pci_bus_id"), str)
                or not re.fullmatch(r"[0-9a-f]{8}:[0-9a-f]{2}:[0-1][0-9a-f]\.[0-7]", card["pci_bus_id"])
                or type(card.get("display_attached")) is not bool):
            raise Incomplete("invalid or unsupported sanitized GPU inventory card")
        if card["index"] in indices or card["pci_bus_id"] in buses:
            raise Incomplete("GPU inventory indices and PCI bus ids must be unique")
        indices.add(card["index"])
        buses.add(card["pci_bus_id"])
        cards.append({**card, "vram_gb": card["vram_mib"] / 1024, "count": len(inventory)})
    run_reviewed(tree, ("gpu_rank", "gpu_problem", "together_ok"), ns)
    if roles is not None:
        mains = [i for i, role in roles.items() if role == "main"] if isinstance(roles, dict) else []
        if (len(roles) < 2 or set(roles.values()) - {"main", "helper"} or len(mains) != 1
                or any(type(i) is not int for i in roles) or not set(roles) <= indices):
            raise Incomplete("--gpu-roles must give exactly one Main and Helpers to inventory cards, none Off")
        order = sorted(i for i, role in roles.items() if role == "helper") + mains
        selected = [card for card in cards if card["index"] in order]
        problems = [ns["gpu_problem"](card, together=True) for card in selected]
        if any(problems):
            raise Incomplete("stock setup refuses the selected cards: " + next(p for p in problems if p))
        if {card["index"] for card in ns["together_ok"](selected)} != set(order):
            raise Incomplete("stock setup does not put the role cards together")
        chosen = sorted(selected, key=lambda card: order.index(card["index"]))
    elif selection == "all":
        chosen = ns["together_ok"](cards)
    else:
        if (not isinstance(selection, list) or len(selection) < 2
                or any(type(i) is not int or i < 0 for i in selection)
                or len(set(selection)) != len(selection) or not set(selection) <= indices):
            raise Incomplete("--gpus must name at least two distinct inventory indices")
        selected = [card for card in cards if card["index"] in selection]
        problems = [ns["gpu_problem"](card, together=True) for card in selected]
        if any(problems):
            raise Incomplete("stock setup refuses the selected cards: " + next(p for p in problems if p))
        chosen = ns["together_ok"](selected)
        order = [card["index"] for card in chosen]
        if selection != order:
            raise Incomplete(f"explicit GPU order is not stock gpu_rank order; stock order: {order}")
    if len(chosen) < 2 or any(card["vram_gb"] < 20 for card in chosen):
        raise Incomplete("multi-GPU variant needs at least two >=20 GiB cards; small-card planning is unreviewed")
    return chosen


def stock_default_recommendation(tree, ns, *, planning_helpers=()):
    """Expose v0.1.42's native NVIDIA defaults as data, never as draft model choices."""
    body = next(n.body for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    nodes = [n for n in body if any(assigned(n, name) for name in ("fams", "feed_late", "names", "rec", "small", "rec_ctx"))
             or (isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                 and isinstance(n.value.func, ast.Attribute) and isinstance(n.value.func.value, ast.Name)
                 and n.value.func.value.id == "names" and n.value.func.attr == "sort")]
    families = [n for n in ast.walk(tree) if assigned(n, "rec_fam")]
    if len(families) != 1:
        raise Incomplete("stock default recommendation moved; review required")
    family_index = max((i for i, n in enumerate(nodes) if assigned(n, "fams")), default=-1) + 1
    nodes.insert(family_index, families[0])
    digest = reviewed_hash(ast.Module(body=nodes, type_ignores=[]))
    if digest not in {DEFAULT_RECOMMENDATION_0_1_42, DEFAULT_RECOMMENDATION_0_1_44,
                      DEFAULT_RECOMMENDATION_0_2_1, DEFAULT_RECOMMENDATION_0_2_10, DEFAULT_RECOMMENDATION_0_2_13}:
        raise Incomplete("stock default recommendation changed; review required")
    if digest in {DEFAULT_RECOMMENDATION_0_2_10, DEFAULT_RECOMMENDATION_0_2_13}:
        # The flat recommendation AND the unchanged RAM clamp are top-level assignments.
        shape = tuple(n.targets[0].id if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                      else "names.sort" if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                      and isinstance(n.value.func, ast.Attribute) and isinstance(n.value.func.value, ast.Name)
                      and n.value.func.value.id == "names" and n.value.func.attr == "sort" else None for n in nodes)
        expected = (DEFAULT_RECOMMENDATION_SHAPE_0_2_13 if digest == DEFAULT_RECOMMENDATION_0_2_13
                    else DEFAULT_RECOMMENDATION_SHAPE_0_2_10)
        if shape != expected:
            raise Incomplete("stock default recommendation changed; review required")
    defaults = dict(ns)
    if digest in {DEFAULT_RECOMMENDATION_0_1_44, DEFAULT_RECOMMENDATION_0_2_1,
                  DEFAULT_RECOMMENDATION_0_2_10, DEFAULT_RECOMMENDATION_0_2_13}:
        installed = [n for n in body if assigned(n, "installed")]
        helper = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "installed_size"), None)
        if (len(installed) != 1 or reviewed_hash(installed[0]) != INSTALLED_CHOICE_0_1_44_1
                or helper is None or reviewed_hash(helper) != INSTALLED_SIZE_0_1_44_1):
            raise Incomplete("stock installed-size default changed; review required")
        # A fresh isolated root has no installed configs. Never execute installed_size's config-file reads.
        defaults["installed"] = None
        run_reviewed(tree, ("menu_families", "recommended_size"), defaults)
    if digest in {DEFAULT_RECOMMENDATION_0_2_1, DEFAULT_RECOMMENDATION_0_2_10, DEFAULT_RECOMMENDATION_0_2_13}:
        tier = [n for statement in body for n in ast.walk(statement) if assigned(n, "tier")]
        if len(tier) != 1 or reviewed_hash(tier[0]) != TIER_CHOICE_0_2_1:
            raise Incomplete("stock tier default changed; review required")
        if planning_helpers:
            run_reviewed(tree, ("effective_vram_gb", "low_ram_vram"), defaults, *planning_helpers)
            run_reviewed(tree, ("tier_pick", "mem_have"), defaults)
        else:
            run_reviewed(tree, ("tier_pick", "low_ram_vram", "mem_have"), defaults)
        exec(compile(ast.Module(body=tier, type_ignores=[]), "<stock-tier>", "exec"), defaults)
    run_reviewed(tree, ("ram_ctx",), defaults)
    def execute(statements):
        exec(compile(ast.Module(body=statements, type_ignores=[]), "<stock-defaults>", "exec"), defaults)
    execute(nodes[:family_index])
    # The reviewed family expression's else arm: native NVIDIA is never Strix Halo. No hardware helper runs.
    defaults["family"] = eval(compile(ast.Expression(families[0].value.orelse),
                                      "<stock-default-family>", "eval"), defaults)
    execute(nodes[family_index + 1:family_index + 4])
    defaults["model"] = defaults["names"][int(defaults["rec"]) - 1]
    defaults["low_ram"] = defaults["low_ram_needed"](defaults["model"], defaults["ram"])
    execute(nodes[family_index + 4:])
    return {"family": defaults["family"], "model": defaults["model"], "context": defaults["rec_ctx"],
            "source": "stock setup default questions (native NVIDIA); informational, not selected"}


def fresh_write_review(tree, body, ns, *, reviews=FRESH_WRITES, since_0222=False) -> None:
    """Match definitions and their caller as one release, never execute the write or its after-carry callback."""
    digests = {}
    for name in FRESH_WRITE_0_2_1:
        nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
        digest = reviewed_hash(nodes[0]) if len(nodes) == 1 else None
        if not any(digest == defs[name] for defs, _, _ in reviews):
            raise Incomplete(f"stock fresh-config {name} changed; review required")
        digests[name] = digest
    matched = next((entry for entry in reviews if entry[0] == digests), None)
    writes = [n for n in body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
              and isinstance(n.value.func, ast.Name) and n.value.func.id == "write_setup_config"]
    if matched is None or len(writes) != 1 or reviewed_hash(writes[0]) != matched[1]:
        raise Incomplete("stock fresh-config write call changed; review required")
    if (since_0222 or matched[0] == FRESH_WRITE_0_2_13) and ns.get("SHAPE_ENGINE") != {}:
        raise Incomplete("stock fresh-config shape engine is not empty; review required")
    if matched[2]:
        after_carry = next(k.value for k in writes[0].value.keywords if k.arg == "after_carry")
        if eval(compile(ast.Expression(after_carry.test), "<stock-after-carry-guard>", "eval"),
                {"__builtins__": {}, "gpu": ns["gpu"]}):
            raise Incomplete("stock setup would run an after-carry config check (UMA); review required")


def dsv41_setup_review(source):
    """Review the complete stock setup closure without admitting DeepSeek to the Qwen planner."""
    from omp_strata import dsv41
    tree = ast.parse(source)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    if (reviewed_hash(tree) != dsv41.SETUP_AST
            or any(name not in functions or reviewed_hash(functions[name]) != digest
                   for name, digest in dsv41.SETUP_FUNCTIONS.items())):
        raise Incomplete("stock DeepSeek setup/packer/smoke/write closure changed; review required")
    return dsv41.TAG


def dsv41_server_review(source, module_sources):
    """DeepSeek's newly reachable leaves, independently of the unchanged Qwen server review."""
    from omp_strata import dsv41
    digests = {path: reviewed_hash(ast.parse(text)) for path, text in module_sources.items()
               if path.endswith(".py")}
    if (reviewed_hash(ast.parse(source)) != dsv41.SERVER_AST
            or server_pinned_path_review(source, (), module_digests=digests) != "0.2.11"
            or any(digests.get(path) != digest for path, digest in dsv41.SERVER_SOURCES.items())
            or sha256_bytes(module_sources.get(dsv41.TEMPLATE, "").encode()) != dsv41.TEMPLATE_SHA256):
        raise Incomplete("stock DeepSeek server/start/template path changed; review required")
    return dsv41.TAG


def budget_lane_review(tree):
    """Select one complete reviewed resident lane; missing, duplicate or mixed-release statements refuse."""
    digests = [reviewed_hash(node) for node in ast.walk(tree) if isinstance(node, ast.stmt)]
    matches = [entry for entry in BUDGET_LANES
               if all(digests.count(digest) == 1 for digest in entry[0] | entry[1].keys() | entry[2])]
    if len(matches) != 1:
        raise Incomplete("stock Unsloth budget planning is unreviewed; review required")
    return matches[0]


def _no_family_sizes(_family):
    raise Incomplete("feed pre-scan reached sizes_of_family")


def _setup_shape_guards(tree, body, ns, family, model, fam, guards, *,
                        since_0222=False, since_0223=False, since_0227=False):
    """Project only the reviewed built-in, explicit --family/--model --yes lane; never run feed/shape IO."""
    declarations = [n for n in tree.body if isinstance(n, ast.AnnAssign)
                    and isinstance(n.target, ast.Name) and n.target.id == "SHAPE_ENGINE"]
    if not declarations:
        return
    digest = lambda node: reviewed_hash(ast.Module(body=[node], type_ignores=[]))
    if (len(declarations) != 1 or reviewed_hash(declarations[0]) != SHAPE_DECLARATION_0_2_13
            or sum(digest(n) == SHAPE_CLEAR_0_2_13 for n in body) != 1):
        raise Incomplete("stock shape-engine projection changed; review required")
    ns["SHAPE_ENGINE"] = ast.literal_eval(declarations[0].value)
    # The requested family is already in FAMILIES. Other-family tables cannot change this guard's result.
    probe = ns | {"a": SimpleNamespace(family=family, yes=True, mtp=None), "fam": fam,
                  "FEED_MODELS": None, "OWN_PATH_FAMILIES": {}, "MULTI_FILE_FAMILIES": {},
                  "_peek": lambda flag: {"--family": family, "--model": model}.get(flag)}
    if since_0222:
        probe.update(HY4_FAMILIES={}, INKLING_FAMILIES={}, model_alias=lambda name: name)
    if since_0223:
        probe["sizes_of_family"] = _no_family_sizes
    if since_0227:
        probe.update(LING32_FAMILIES={}, QWEN4_FAMILIES={})
    for pin, label in guards.items():
        nodes = [n for n in body if digest(n) == pin]
        if len(nodes) != 1 or not isinstance(nodes[0], ast.If):
            raise Incomplete(f"stock {label} guard changed; review required")
        if eval(compile(ast.Expression(nodes[0].test), "<stock-feed-shape-guard>", "eval"), probe):
            raise Incomplete(f"stock setup requires an unreviewed {label} lane")


def _setup_config_body(source, body, module_digest, preamble_digest):
    """Review the moved module and its main seam; project identity aliases instead of importing stock code."""
    seams = [i for i, n in enumerate(body) if isinstance(n, ast.ImportFrom)
             and n.module == "strata_control" and any(a.name == "setup_config" for a in n.names)]
    if source is None or len(seams) != 1:
        raise Incomplete("stock config assembly moved; review required")
    tree = ast.parse(source)
    module_hash = lambda nodes: reviewed_hash(ast.Module(body=nodes, type_ignores=[]))
    if (reviewed_hash(tree) != module_digest
            or module_hash(body[seams[0]:seams[0] + 3]) != SETUP_CONFIG_SEAM_0_2_13
            or module_hash([n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))])
               != SETUP_CONFIG_IMPORTS_0_2_13):
        raise Incomplete("stock setup_config module or caller changed; review required")
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "config_for"]
    if len(functions) != 1:
        raise Incomplete("stock config_for moved; review required")
    config_body = functions[0].body
    starts = [i for i, n in enumerate(config_body) if assigned(n, "profile")]
    if len(starts) != 1 or module_hash(config_body[:starts[0]]) != preamble_digest:
        raise Incomplete("stock config_for identity bindings changed; review required")
    return config_body, starts[0], seams[0], literal_constants(source, ("UMA_WIN_RESERVE_MIB",))


def stock_plan(source, *, family, model, context, ram, vram=None, kv="int8", gpu=None, port=18090, reviewed=True,
               cpu_cores=None, parallel=None, tips=False, gpu_inventory=None, gpus=None, engine_version=None,
               gpu_roles=None, layer_split="auto", kv_streaming="auto", gpu_arch: str | None = None,
               setup_config_source=None, low_ram="off", strata_tag=""):
    """Evaluate stock pure choices and config assembly for Windows NVIDIA single-card or layer-split plans.

    No setup main/import is executed. A context past the trained 262144 gets stock resolve_rope's default (yarn,
    factor context / 262144, experimental upstream). Other backends, calibration measurements and vision need their
    own reviewed planner. Explicit low-RAM planning is limited to the reviewed RTX 5090 qwen IQ3_S screen.
    `parallel` plans stock `--parallel N` (refused where stock warns about N for this card); `tips` also returns the
    engine flags stock setup's printed host recommendations name for this host (`stock_tips`) and the RAM they need.
    True selects every printed tip; a mapping selects only its flag keys, for inherited profile decisions.
    `gpu_roles` ({index: "main"/"helper"}, stock --gpu-roles) replaces `gpus`; `layer_split` is stock's "auto" or
    a manual first layer of the second card (stock order, or Helpers by card number then Main with roles).
    """
    tree = ast.parse(source)
    strata_version = release_version(strata_tag) or ()
    since_0222 = strata_version >= (0, 2, 22)
    since_0223 = strata_version >= (0, 2, 23)
    terminal = has_terminal_layout(strata_tag) or engine_version == (0, 1, 62)
    setup_review = FLAT_SETUP_REVIEW
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    if terminal:
        setup_review = TERMINAL_SETUP_REVIEWS[max(
            (floor for floor in TERMINAL_SETUP_REVIEWS if floor <= strata_version), default=(0, 2, 16))]
        support_names = {"auto_drafter", "move_over_old_layout", "OLD_LAYOUT_FILES", "OLD_LAYOUT_DIRS",
                         "ENGINE_SOURCE_ENTRIES", "TERMINAL_ENTRIES", "find_in", "own_files_in",
                         "data_folder", "data_folder_for", "PARALLEL_CELL_BYTES", "PARALLEL_PIN_SHARE",
                         "get_llama_cpp", "llama_override", "gguf_py_env"}
        if since_0222:
            support_names.update({"model_alias", "work_budget_key", "WORK_BUDGET_KEY", "flag_value"})
        if since_0223:
            support_names.update({"custom_requested", "run_tag", "add_custom_fields", "_CUSTOM", "_OWN_FIRST",
                                  "gguf_dir_shards", "gguf_dir_problem"})
        support = [n for n in tree.body if getattr(n, "name", None) in support_names
                   or isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) in support_names
                   or since_0223 and isinstance(n, ast.AnnAssign) and getattr(n.target, "id", None) in support_names]
        main_digest, support_digest = setup_review["entry"]
        if (reviewed_hash(main) != main_digest
                or reviewed_hash(ast.Module(body=support, type_ignores=[])) != support_digest):
            raise Incomplete("stock terminal setup argv, migration or staged-input path changed; review required")
    multi_input = gpu_inventory is not None or gpus is not None or gpu_roles is not None
    if low_ram not in ("off", "on"):
        raise Incomplete("low_ram: only explicit off or on is reviewed")
    low_ram_screen = (low_ram == "on"
                      and engine_version == (0, 1, 59) and context in (131072, 262144)
                      and (family, model) == ("qwen", "IQ3_S")
                      and not multi_input and isinstance(vram, (int, float)) and 30 <= vram <= 33
                      and gpu_arch == "120" and parallel is None and cpu_cores is None and not tips)
    if low_ram == "on" and not low_ram_screen:
        raise Incomplete("low_ram on is reviewed only for the v0.2.13 RTX 5090 qwen IQ3_S screen")
    if terminal and (family, model) not in {("qwen", "IQ3_S"), ("coder", "IQ1_M")}:
        raise Incomplete("terminal setup is reviewed only for the built-in qwen IQ3_S and coder IQ1_M lanes")
    if kv_streaming not in ("auto", "off"):
        raise Incomplete("kv_streaming: only stock auto or off is reviewed")
    if kv_streaming == "off" and multi_input:
        raise Incomplete("kv_streaming off requires a single-card plan")
    if multi_input and (gpu is not None or vram is not None):
        raise Incomplete("cannot mix scalar gpu/vram with multi-GPU inventory/gpus inputs")
    if multi_input and (gpu_inventory is None or (gpus is None) == (gpu_roles is None)):
        raise Incomplete("multi-GPU planning requires gpu_inventory and exactly one of gpus or gpu_roles")
    if (not isinstance(layer_split, str) or not re.fullmatch(r"auto|[1-9][0-9]?", layer_split)
            or layer_split != "auto" and not multi_input):
        raise Incomplete("layer_split is stock's auto, or one manual split point for two cards in stock order")
    if not multi_input:
        gpu = 0 if gpu is None else gpu
        if type(gpu) is not int or gpu < 0 or not isinstance(vram, (int, float)) or isinstance(vram, bool):
            raise Incomplete("single-GPU planning requires a nonnegative index and scalar VRAM")
    constants = literal_constants(source, ("MODELS", "HF_REVISIONS", "LOW_RAM_HEADROOM_GB", "MIN_DRIVER",
                                          "MIN_ENGINE", "RESIDENT_ENGINE", "CONTEXTS"))
    # The planner's family URL does not implement stock's per-model Hub revision/quant overrides.
    # Refuse before the host-shape gates so new v3.1 catalog entries cannot mask this boundary.
    spec = constants["MODELS"].get(model, {})
    if spec.get("revision") or spec.get("quant", model) != model:
        raise Incomplete("per-model Hub revision/quant (Unsloth v3.1) is unreviewed")
    ns = dict(constants, math=SimpleNamespace(ceil=math.ceil, isfinite=math.isfinite),
              __builtins__={"str": str, "float": float, "int": int, "round": round, "len": len,
                            "max": max, "min": min, "ValueError": ValueError, "isinstance": isinstance, "list": list,
                            "sum": sum, "any": any, "enumerate": enumerate, "dict": dict,
                            "sorted": sorted, "bool": bool, "tuple": tuple})
    current_lane = tuple(constants["MIN_ENGINE"]) >= (0, 1, 42)
    gsq_lane = tuple(constants["MIN_ENGINE"]) >= (0, 1, 44)
    component_lane = tuple(constants["MIN_ENGINE"]) >= (0, 1, 45)
    local_fp4 = (family, model) == ("nvfp4", "NVFP4-QAD")
    # MIN_ENGINE is setup's compatibility floor, not the selected component. Keep earlier lane refusals intact.
    quality_lane = engine_version == (0, 1, 57) and any(
        assigned(node, "FAMILIES") and reviewed_hash(node) == FAMILIES_0_2_11 for node in tree.body)
    budget_pro = ((family, model) in UNSLOTH_RESIDENT_PRO and context == 262144
                  and not multi_input and 90 <= vram <= 100 and cpu_cores == (8, 16) and kv == "int8"
                  and (model in ("UD-IQ4_XS", "UD-Q4_K_XL") and parallel == 4 and kv_streaming == "auto"
                       or quality_lane and model != "UD-IQ4_XS" and parallel is None
                       and kv_streaming in ("auto", "off")))
    budget_non_planning = set()
    if budget_pro:
        budget_statements, budget_helpers, budget_non_planning = budget_lane_review(tree)
    checkpoint = None
    if local_fp4:
        nodes = [node for node in tree.body if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name)
            and target.value.id == "NVFP4_REPOS" and isinstance(target.slice, ast.Name)
            and target.slice.id == "NVFP4_FP4LOCAL_REPO" for target in node.targets)]
        if len(nodes) != 1 or reviewed_hash(nodes[0]) != nvfp4.CHECKPOINT_AST_SHA256:
            raise Incomplete("stock NVFP4-QAD checkpoint table changed; review required")
        checkpoint = ast.literal_eval(nodes[0].value)
    if component_lane:
        coder = (family, model) == ("coder", "IQ1_M") and context in (131072, 262144)
        qwen = (family, model, context) == ("qwen", "IQ3_S", 262144) or local_fp4 and context == 262144
        if (kv != "int8" or not (
                coder and not multi_input and 30 <= vram <= 33 and parallel is None and cpu_cores is None
                or qwen and not multi_input and 90 <= vram <= 100 and cpu_cores == (8, 16)
                   and (parallel == 4 or quality_lane and not local_fp4 and parallel is None)
                or qwen and not local_fp4 and multi_input and parallel is None and cpu_cores is None
                or low_ram_screen
                or budget_pro)):
            raise Incomplete("v0.2.1 planning is reviewed only for the 5090 coder, PRO slots4 and 4090+3090 lanes")
    if engine_version is not None and (not isinstance(engine_version, tuple) or not engine_version
                                      or any(type(n) is not int or n < 0 for n in engine_version)
                                      or engine_version < tuple(constants["MIN_ENGINE"])):
        raise Incomplete("component engine version is below MIN_ENGINE or invalid")
    if gsq_lane and not local_fp4 and not budget_pro and (family, model) not in {("qwen", "IQ3_S"), ("coder", "IQ1_M")}:
        raise Incomplete("v0.1.44 planning is reviewed only for qwen IQ3_S and coder IQ1_M")
    if multi_input and not current_lane:
        raise Incomplete("multi-GPU planning requires the reviewed stock v0.1.42 lane")
    if current_lane and not budget_pro and constants["MODELS"].get(model, {}).get("budget"):
        raise Incomplete("v0.1.42 budget planning is unreviewed")
    # v0.1.40.1: literal KV byte counts feed arithmetic; the display reserve is advisory text only.
    optional_constants = {"UNSLOTH_SHARDS", "UNSLOTH_IQ4_XS_SHARDS", "UNSLOTH_RAM_LEFT_GB", "SMALL_CARD_GB",
                          "DRAFT_VOCAB_MIB", "DESKTOP_RESERVE_MIB", "REMOTE_EXPERT_OPT", "KV_CELL_BYTES",
                          "DISPLAY_RESERVE_MIB", "HELPER_CACHE_FLAGS", "SPLIT_MIN_VRAM_GB",
                          "UNSLOTH_BIG_SHARDS", "RECOMMENDED_SIZES", "MEMORY_TIERS", "MTP_VRAM_GB",
                          "POOL_WORKERS_CAP", "GYRO_FILES", "TIER_SYSTEM_RESERVE_GB",
                          "UNSLOTH_V31_SHARDS", "UNSLOTH_Q4_V31_SHARDS"}
    ns.update(literal_constants(source, {name for name in optional_constants
                                         if any(assigned(node, name) for node in tree.body)}))
    if budget_pro:
        ns.update(literal_constants(source, ("UNSLOTH_RESIDENT_BESIDE_GB", "UD_FIT_CARD_GB")))
    if "TIER_SYSTEM_RESERVE_GB" in ns and (
            type(ns["TIER_SYSTEM_RESERVE_GB"]) is not float or ns["TIER_SYSTEM_RESERVE_GB"] != 5.0):
        raise Incomplete("stock informational tier reserve changed; review required")
    selected = planning_cards(tree, ns, gpu_inventory, gpus, roles=gpu_roles) if multi_input else []
    if component_lane and selected and sorted(card["name"] for card in selected) != [
            "NVIDIA GeForce RTX 3090", "NVIDIA GeForce RTX 4090"]:
        raise Incomplete("v0.2.1 layer split is reviewed only for the RTX 4090 + RTX 3090 pair")
    if selected and layer_split != "auto" and len(selected) != 2:
        raise Incomplete("a manual layer split is reviewed only for two cards")
    # Stock sizes on the main GPU: the first card of a plain split, the Main card (last) with roles.
    sizing = (selected[-1] if gpu_roles else selected[0]) if selected else None
    if sizing:
        gpu, vram = sizing["index"], sizing["vram_gb"]
    ns["hf"] = lambda repo: f"{HF}/{repo}/resolve/{constants['HF_REVISIONS'][repo]}/"
    families = next((n for n in tree.body if assigned(n, "FAMILIES")), None)
    pure_names = {"low_ram_needed", "low_ram_gpu_gb", "low_ram_resident", "ctx_ram_need", "resolve_rope",
                  "derived_factor"}
    # Reviewed advisory/argv and per-model shard arithmetic only; never load the hardware or IO helpers.
    pure_names |= {n.name for n in tree.body if isinstance(n, ast.FunctionDef)
                   and n.name in {"small_card_note", "desktop_reserve_note", "hybrid_pool_workers",
                                  "recommend_pool_workers", "model_file", "model_shards",
                                  "recommend_remote_expert_opt"}}
    # kv_streaming_ram_gb is byte-count arithmetic; two_socket_note and v0.1.41's compute_mode_warning only build text.
    pure_names |= {n.name for n in tree.body if isinstance(n, ast.FunctionDef)
                   and n.name in {"kv_streaming_ram_gb", "two_socket_note", "compute_mode_warning"}}
    if constants["MODELS"].get(model, {}).get("budget") and not budget_pro:
        pure_names |= {"resident_budget_gib", "budget_choice"}
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in pure_names]
    if families is None or {f.name for f in funcs} != pure_names:
        raise Incomplete("stock pure planning functions missing")
    # v0.1.41 adds any(a.split(...) for a in args) to this pure helper. Admit that exact body through the existing
    # reviewed-helper mechanism, not any/split/comprehensions in pure_exec's general vocabulary.
    remote_opt = next((f for f in funcs if f.name == "recommend_remote_expert_opt"), None)
    if remote_opt is not None and (REVIEWED_HELPERS_0_1_40_2 | REVIEWED_HELPERS_0_2_2).get(
            reviewed_hash(remote_opt)) == remote_opt.name:
        funcs.remove(remote_opt)
        if reviewed_hash(remote_opt) in REVIEWED_HELPERS_0_2_2:
            if "TIER_SYSTEM_RESERVE_GB" not in ns:
                raise Incomplete("stock informational tier reserve missing; review required")
            run_reviewed(tree, ("gpu_sel",), ns)
        run_reviewed(tree, (remote_opt.name,), ns)
    planning_helpers = setup_review.get("helpers", ())
    if gsq_lane:
        run_reviewed(tree, ("unsloth_default_env",), ns, *planning_helpers)
    if component_lane:
        changed = {"recommend_pool_workers", "low_ram_gpu_gb", "low_ram_resident"}
        shared = changed | {"home", "ple_ram_platform_ok"}
        if planning_helpers:
            run_reviewed(tree, shared, ns)
            run_reviewed(tree, ("engine_exe",), ns, *planning_helpers)
        else:
            run_reviewed(tree, shared | {"engine_exe"}, ns)
        if terminal:
            run_reviewed(tree, ("low_ram_needed", "ram_short_of_arena"), ns, REVIEWED_HELPERS_0_2_16)
            changed.add("low_ram_needed")
        funcs = [f for f in funcs if f.name not in changed]
    rope = next((f for f in funcs if f.name == "resolve_rope"), None)
    if rope is not None and REVIEWED_HELPERS_0_2_7.get(reviewed_hash(rope)) == rope.name:
        funcs.remove(rope)
        run_reviewed(tree, (rope.name,), ns)
    model_file = next((f for f in funcs if f.name == "model_file"), None)
    if model_file is not None and REVIEWED_HELPERS_0_2_11.get(reviewed_hash(model_file)) == "model_file":
        funcs.remove(model_file)
        run_reviewed(tree, ("model_quant", "model_file"), ns)
    if reviewed_hash(families) == FAMILIES_0_2_11:
        # Only this exact statement may use the v3.1 shard-table comprehension and .items().
        exec(compile(ast.Module(body=[families], type_ignores=[]), "<stock-families>", "exec"), ns)
        pure_exec(funcs, ns)
    else:
        pure_exec([families, *funcs], ns)
    if any(isinstance(n, ast.FunctionDef) and n.name == "kv_streaming_need_gb" for n in tree.body):
        run_reviewed(tree, ("kv_streaming_need_gb",), ns, *planning_helpers)
    if (model not in ns["MODELS"] or family not in ns["FAMILIES"] or context not in ns["CONTEXTS"]
            or context <= 8192 or kv not in ("int8", "q4_0")):
        raise Incomplete("variant outside the reviewed text-only planning surface")
    spec, fam = ns["MODELS"][model], ns["FAMILIES"][family]
    budget_model = bool(spec.get("budget"))
    if family not in spec.get("families", ("qwen", "swift")):
        raise Incomplete("model/family unsupported by stock setup")
    if (not math.isfinite(ram) or not math.isfinite(vram) or vram < 20
            or (ns["low_ram_needed"](model, ram) and low_ram == "off" if not budget_model else ram < spec["ram_gb"])):
        raise Incomplete("variant requires low-RAM mode or a smaller GPU; not silently degraded")
    need = ns["ctx_ram_need"](model, context, low_ram == "on")
    if need is not None and need > ram:
        raise Incomplete("variant exceeds stock setup's RAM recommendation")
    scaling, scale = ns["resolve_rope"](context, None, None)
    shard_count = 0 if local_fp4 else ns["model_shards"](fam, model) if "model_shards" in ns else fam.get("shards", 2)
    model_files = [ns["model_file"](fam, model, i) if "model_file" in ns else fam["file"].format(q=model, i=i)
                   for i in range(1, shard_count + 1)]
    body = main.body
    _setup_shape_guards(tree, body, ns, family, model, fam, setup_review["guards"],
                        since_0222=since_0222, since_0223=since_0223, since_0227=strata_version >= (0, 2, 27))
    starts = [i for i, n in enumerate(body) if assigned(n, "args")]
    config_body, model_args_end = body, starts[0] if len(starts) == 1 else None
    if not starts:
        module_digest, preamble_digest = setup_review["config"]
        config_body, start, model_args_end, config_constants = _setup_config_body(
            setup_config_source, body, module_digest, preamble_digest)
        starts = [start]
        ns.update(config_constants)
    ends = [i for i, n in enumerate(config_body) if assigned(n, "cfg_path")]
    if len(starts) != 1 or not any(i > starts[0] for i in ends):
        raise Incomplete("stock config assembly moved; review required")
    end = next(i for i in ends if i > starts[0])
    notes, warnings = [], []
    scratch = Path("/tmp/omp-strata-plan")  # Paths are assembled, never created or opened.
    # Stock's explicit "on" chooses the resident variant only when its reviewed MTP-aware fit rule says so.
    resident = low_ram == "on" and ns["low_ram_resident"](model, ram, vram, context, kv)
    ns.update(family=family, model=model, fam=fam, ctx=context, ram=ram, kv=kv, low_ram=low_ram == "on",
              resident=resident, budget=None, q4_split=False, vision="none", esp=None, hip=False,
              ready=local_fp4, in_budget=False,
              multi=[card["index"] for card in selected], draft_vocab=None,
              scaling=scaling, rope_scale=scale, eng=scratch / "engine", EXE="strata.exe", ROOT=scratch,
              pack=scratch / "pack", shards=[scratch / f"shard{i}" for i in range(1, shard_count + 1)],
              ple=scratch / "shard2",
              rt=scratch / "mtp", tag=fam["tag"] + model, lib_dirs=[], port=port,
              gpu=sizing or {"index": gpu, "count": 1, "vram_gb": vram},
              engine_ver=engine_version or tuple(constants["MIN_ENGINE"]),
              CONTROL=False, _CONTROL_HOME=None,
              a=SimpleNamespace(low_ram=low_ram, kv_streaming=kv_streaming, resident_budget_gib=None, gpu=gpu,
                                vram_reserve_mib=None, browser=None, parallel=parallel, vision_tokens=None,
                                host="127.0.0.1", api_key=None, layer_split=layer_split,
                                no_remote_expert_opt=False, replicas=None, replica_profile=False, images=None,
                                mtp=None, _roles=dict(gpu_roles) if gpu_roles else None,
                                _roles_explicit=bool(gpu_roles)),
              ok=notes.append, say=notes.append, warn=warnings.append, is_wsl=lambda: False,
              WIN=True, linux_desktop=lambda: False)  # Fixed native Windows lane; no ambient environment reads.
    if since_0222:
        ns["gpu_uma"] = bool(ns["gpu"].get("uma"))
    if local_fp4:
        prepared = scratch / "models" / nvfp4.REPOSITORY.replace("/", "--") / "prepared"
        ns.update(models_dir=scratch / "models", pack=prepared / "pack", ple=prepared / "ple-nvfp4.gguf",
                  rt=prepared / "mtp/rt", rp={"dense": prepared / "dense.gguf"},
                  prepared_done=lambda model, models_dir: False)
    # The host's (performance, efficiency) physical cores as stock cpu_cores() counts them: a planning input like RAM
    # and VRAM, never read from the planning machine. None: cores all alike. Install refuses a host whose stock
    # setup plans another --pool-workers.
    ns["cpu_cores"] = lambda: cpu_cores
    ns["cuda_tk"] = 13  # CUDA-12 hosts are outside this RTX 30/40/50, driver >= 580 lane; install refuses their config.
    ns["rotational_disk"] = lambda path: None  # Stock returns None on Windows; never probe the planning host's disk.
    # v0.1.40.1: these probes only gate tips, never args/config. Suppress the display tip and use unknown sockets;
    # never run nvidia-smi or the planning machine's CPU topology probe. Exact callsites above enforce that boundary.
    ns["gpu_drives_display"] = lambda gpu: False
    ns["cpu_sockets"] = lambda: None
    ns["gpu_compute_mode"] = lambda index: "Default"  # Exact v0.1.41 advisory block only; never run nvidia-smi.
    ns["is_arm64"] = lambda: False  # The selected asset lane is windows-x86_64; never read the planning machine.
    if any((isinstance(node, ast.FunctionDef) and node.name == "is_gb10")
           or (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "is_gb10")
           for node in ast.walk(tree)):
        run_reviewed(tree, ("is_gb10",), ns)
    ns["chosen"] = selected or [ns["gpu"]]
    default_recommendation = None
    if current_lane:
        default_recommendation = (stock_default_recommendation(tree, ns, planning_helpers=planning_helpers)
                                  if planning_helpers
                                  else stock_default_recommendation(tree, ns))
    if default_recommendation:
        notes.append("Stock host default (informational, draft choices unchanged): "
                     f"{default_recommendation['family']} {default_recommendation['model']}, "
                     f"{default_recommendation['context']} tokens.")
    if budget_pro:
        assert not ns["gpu"].get("uma")
        ns["sys"] = SimpleNamespace(platform="win32")
        run_reviewed(tree, tuple(name for name in ("uma_holds_experts", "unsloth_budget")
                                 if name in budget_helpers.values()), ns)
        choices = [n for n in body if assigned(n, "in_budget")]
        if len(choices) != 1 or reviewed_hash(choices[0]) not in budget_statements:
            raise Incomplete("stock Unsloth budget gate changed; review required")
        exec(compile(ast.Module(body=choices, type_ignores=[]), "<stock-budget-gate>", "exec"), ns)
        if ns["in_budget"]:
            raise Incomplete("stock Unsloth budget planning unreviewed; all experts must fit in RAM")
    elif budget_model:
        choices = [n for n in ast.walk(tree) if assigned(n, "budget") and isinstance(n.value, ast.Call)
                   and isinstance(n.value.func, ast.Name) and n.value.func.id == "budget_choice"]
        if len(choices) != 1 or "UNSLOTH_RAM_LEFT_GB" not in ns:
            raise Incomplete("stock RAM budget choice moved; review required")
        pure_exec(choices, ns)
    if gsq_lane:
        model_args = [n for n in body[:model_args_end] if isinstance(n, ast.If)
                      and any(assigned(branch, "model_args") for branch in n.orelse)]
        if len(model_args) != 1 or reviewed_hash(model_args[0]) != (MODEL_ARGS_0_2_1 if component_lane else MODEL_ARGS_0_1_44):
            raise Incomplete("stock GSQ-RCO model arguments changed; review required")
        # Ready paths are projected above, never obtained through stock file/directory lookup.
        branch = model_args[0].body if local_fp4 else model_args[0].orelse
        pure_exec([n for n in branch if assigned(n, "model_args")], ns)
    parallel_planned = False
    non_planning, work_budget = setup_review.get("non_planning", ()), setup_review.get("work_budget")
    for node in config_body[starts[0]:end]:
        digest = reviewed_hash(node)
        if digest == (OPT_IN_PARALLEL_0_2_16 if terminal else OPT_IN_PARALLEL_0_1_39):
            if parallel is not None:
                ns.update(literal_constants(source, ("PARALLEL_MAX", "PARALLEL_SHARE", "PARALLEL_HELD",
                                                     "PARALLEL_COST_NOTE")))
                helpers = ("parallel_slot_gb", "parallel_recommend", "parallel_note")
                if terminal:
                    ns.update(literal_constants(source, ("PARALLEL_CELL_BYTES", "PARALLEL_PIN_SHARE")))
                    run_reviewed(tree, (*helpers, "_parallel_kv_tok", "parallel_pinned_gb", "parallel_ram_fits"),
                                 ns, REVIEWED_HELPERS_0_2_16)
                else:
                    run_reviewed(tree, helpers, ns)
                exec(compile(ast.Module(body=[node], type_ignores=[]), "<stock-setup-parallel>", "exec"), ns)
                parallel_planned = True
        elif digest in non_planning:
            # Check all tests in these reviewed if/elif chains; none of their bodies may run.
            while True:
                if eval(compile(ast.Expression(node.test), "<stock-setup-lane>", "eval"), ns):
                    raise Incomplete("stock setup requires an unreviewed planning lane")
                if not node.orelse:
                    break
                node, = node.orelse
        elif digest == work_budget:
            if (ns["work_budget"] is not None or "--resident-budget-gib" in ns["args"]
                    or "ui_budget_work_gib" in ns["cfg"]):
                raise Incomplete("stock setup requires an unreviewed work-budget config")
        elif digest == STREAM_NEED_0_2_10:
            if "kv_streaming_need_gb" not in ns:
                raise Incomplete("stock kv_streaming_need_gb missing for its reviewed caller; review required")
            exec(compile(ast.Module(body=[node], type_ignores=[]), "<stock-stream-need>", "exec"), ns)
        elif digest == PLE_DISK_0_2_1 and component_lane:
            # v0.2.1 disk and SSD/PLE IO are unreachable on Windows; check BOTH guards, not just `disk`.
            if ns["disk"] or ns["ple_ram_platform_ok"]():
                raise Incomplete("stock PLE planning requires an unreviewed platform")
        elif digest == CONFIG_0_2_1 and component_lane:
            exec(compile(ast.Module(body=[node], type_ignores=[]), "<stock-native-config>", "exec"), ns)
        elif (digest in {MULTI_CONFIG_0_2_2, MULTI_CONFIG_0_2_8, MULTI_CONFIG_0_2_9, ROLES_CONFIG_0_2_2}
              and component_lane):
            multi_block = digest != ROLES_CONFIG_0_2_2
            role = node.body[2] if multi_block else node
            rest = node.body[:2] + node.body[3:] if multi_block else []
            hip, hip_ns = None, ns
            if digest == MULTI_CONFIG_0_2_8:
                rest, hip = rest[:-1], rest[-1]
            elif digest == MULTI_CONFIG_0_2_9:
                rest, replica, hip = rest[:-2], rest[-2], rest[-1]
                probe = {"__builtins__": {"getattr": getattr}, "a": ns["a"],
                         "os": SimpleNamespace(environ=scrubbed_env(REPLICA_ENV_PROBE))}
                if eval(compile(ast.Expression(replica.test), "<stock-replica-guard>", "eval"), probe):
                    raise Incomplete("stock setup would apply an unreviewed replica profile; review required")
                hip_ns = ns | {"replica_done": False}  # the only value a false replica guard leaves
            if hip is not None and eval(compile(ast.Expression(hip.test), "<stock-hip-guard>", "eval"), hip_ns):
                raise Incomplete("stock setup requires an unreviewed HIP layer-split lane; review required")
            # getattr and the roles' dict writes run only in these exact reviewed blocks, never in pure_exec's namespace.
            reviewed = {"__builtins__": {"getattr": getattr, "isinstance": isinstance, "len": len, "list": list,
                                         "set": set, "sorted": sorted, "str": str}, "a": ns["a"], "cfg": ns.get("cfg")}
            active = eval(compile(ast.Expression(role.test), "<stock-roles-guard>", "eval"), reviewed)
            if active and not gpu_roles:
                raise Incomplete("stock setup requires unreviewed GPU roles; review required")
            if multi_block and ns["multi"]:
                pure_exec(rest, ns)
            if active and (digest == ROLES_CONFIG_0_2_2 or ns["multi"]):
                # Explicit --gpu-roles: stock's own role mirror (gpu_order, gpu_roles) on the planned config.
                exec(compile(ast.Module(body=[role], type_ignores=[]), "<stock-gpu-roles>", "exec"), reviewed)
        elif digest in (NON_PLANNING_BRANCHES_0_1_39 | NON_PLANNING_BRANCHES_0_1_42 |
                        NON_PLANNING_BRANCHES_0_1_44 | NON_PLANNING_BRANCHES_0_2_1 |
                        NON_PLANNING_BRANCHES_0_2_12 | NON_PLANNING_BRANCHES_0_2_13 | budget_non_planning
                        | ({EXPLICIT_MTP_0_2_16} if terminal else set())):
            # Only these exact reviewed guards can bypass validation of their unreachable IO/opt-in bodies.
            if eval(compile(ast.Expression(node.test), "<stock-setup-lane>", "eval"), ns):
                raise Incomplete("stock setup requires an unreviewed planning lane")
            pure_exec(node.orelse, ns)
        else:
            pure_exec([node], ns)
    if parallel is not None and not parallel_planned:
        raise Incomplete("stock setup --parallel branch is missing or changed; review required")
    if "recommend_pool_workers" in pure_names:
        recommendations = [n for n in config_body[end + 1:] if isinstance(n, ast.If)
                           and any(isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name)
                                   and sub.func.id == "recommend_pool_workers"
                                   for branch in n.orelse for sub in ast.walk(branch))]
        if (len(recommendations) != 1
                or ast.dump(recommendations[0].test) != ast.dump(ast.parse("cal is not None", mode="eval").body)):
            raise Incomplete("stock CPU worker recommendation moved; review required")
        # A fresh isolated install has no saved calibration. Evaluate its whole default branch, never its IO sibling.
        if component_lane:
            note = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "pool_workers_note"), None)
            if (reviewed_hash(recommendations[0]) != CPU_RECOMMENDATION_0_2_1
                    or note is None or reviewed_hash(note) != POOL_NOTE_0_2_1):
                raise Incomplete("stock CPU advice changed; review required")
            # Only the first assignment changes cfg; the two loops are advisory CPU topology probes.
            pure_exec(recommendations[0].orelse[:1], ns)
        else:
            pure_exec(recommendations[0].orelse, ns)
    cfg = ns["cfg"]
    if component_lane:
        fresh_write_review(tree, body, ns, reviews=setup_review["fresh_writes"], since_0222=since_0222)
        cfg["args_written"] = list(cfg["args"])
    if warnings:
        raise Incomplete("stock setup warns about the requested variant: " + warnings[0])
    roles = {str(i): role for i, role in sorted(gpu_roles.items())} if gpu_roles else None
    setup_args = {"family": family, "model": model, "context": context, "kv": kv, "vision": "no",
                  "experimental_speed_projection": "off", "low_ram": low_ram,
                  **({"gpus": ns["multi"], "layer_split": layer_split, **({"gpu_roles": roles} if roles else {})}
                     if selected else {"gpu": gpu}),
                  **({"parallel": parallel} if parallel else {}),
                  **({"kv_streaming": "off"} if kv_streaming == "off" else {})}
    if (cfg.get("gpu") != (ns["multi"] if selected else gpu) or cfg.get("gpus_asked") is not True
            or (cfg.get("layer_split") != layer_split if selected else "layer_split" in cfg)
            or roles is not None and (cfg.get("gpu_roles") != roles or cfg.get("gpu_order") != "as_given")):
        raise Incomplete("stock setup GPU selection, roles or layer split changed; review required")
    if budget_pro and cfg.get("env") != ns["unsloth_default_env"](family, model, False, False):
        raise Incomplete("stock Unsloth setup environment changed; review required")
    if reviewed and set(cfg) != generated_config_keys(setup_args, args_written=component_lane, setup_env=budget_pro):
        raise Incomplete("stock setup writes unreviewed config keys")
    if selected and "--remote-expert-opt" in cfg["args"]:
        raise Incomplete("plain stock layer split unexpectedly enables a helper-cache flag; review required")
    stock_tips, tips_ram = None, None
    if tips:
        # The host recommendations stock setup prints after writing this config (text only; nothing changes unless
        # the user adds the named flags to the config's args). Pinned tips are the engine flags they name.
        names = ("PREFILL_BIG_RAM_GB", "PREFILL_RISK_RAM_GB", "HEADROOM_RAM_GB", "AGENT_CACHE_FREE_GB",
                 "AGENT_CACHE_MIB", "SMALL_VISION_VRAM_GB")
        ns.update(literal_constants(source, names))
        if any(isinstance(n, ast.FunctionDef) and n.name == "bare_auto_is_32768" for n in tree.body):
            if sizing is None and gpu_arch is None:
                raise Incomplete("tips planning needs the reviewed compute capability of host.gpu_model")
            tips_gpu = sizing if sizing is not None else {**ns["gpu"], "arch": gpu_arch}
            tips_ns = ns | {"os": SimpleNamespace(environ=scrubbed_env(NV_CHUNK_ENV_PROBE))}
            if terminal:
                run_reviewed(tree, ("arg_after", "bench_tips"), tips_ns)
                run_reviewed(tree, ("bare_auto_is_32768",), tips_ns, REVIEWED_HELPERS_0_2_16)
            else:
                run_reviewed(tree, ("arg_after", "bench_tips", "bare_auto_is_32768"), tips_ns)
            printed = tips_ns["bench_tips"](cfg["args"], cfg.get("env"), ram, spec["ram_gb"], vram,
                                             "none", True, tips_gpu)
        else:
            run_reviewed(tree, ("arg_after", "bench_tips"), ns)
            printed = ns["bench_tips"](cfg["args"], cfg.get("env"), ram, spec["ram_gb"], vram, "none", True)
        cache = f"tip: for several agents or clients at once, --conversation-cache-mib {ns['AGENT_CACHE_MIB']} in"
        stock_tips = {}
        if any(t.startswith(cache) for t in printed):
            stock_tips["--conversation-cache-mib"] = str(ns["AGENT_CACHE_MIB"])
        if any(t.startswith("tip: with ") and "--prefill auto:32768 in the config's args" in t for t in printed):
            stock_tips["--prefill"] = "auto:32768"
        if tips is not True:
            stock_tips = {flag: value for flag, value in stock_tips.items() if flag in tips}
        # The RAM each printed tip assumes: its own threshold on the PC's RAM, and the cache's budget free at start.
        tips_ram = {"min_total_ram_gib": max([math.ceil(ns["PREFILL_BIG_RAM_GB"])] * ("--prefill" in stock_tips)
                                             + [math.ceil(spec["ram_gb"] + ns["AGENT_CACHE_FREE_GB"])]
                                             * ("--conversation-cache-mib" in stock_tips), default=0),
                    "extra_available_ram_gib": math.ceil(ns["AGENT_CACHE_MIB"] / 1024)
                    * ("--conversation-cache-mib" in stock_tips)}
    # Evaluate setup's own fresh-install disk formula, reserving the larger CPU-pack branch on either CPU.
    disk_nodes = [n for n in body if assigned(n, "need")
                  and any(isinstance(x, ast.Name) and x.id == "to_fetch" for x in ast.walk(n.value))]
    # v0.2.2: margin, real, need; v0.2.3 adds mtp_fetch; v0.2.11 adds the low-RAM experts.bin copy_gb.
    split_disk = []
    for i, node in enumerate(body):
        if assigned(node, "margin"):
            mtp_fetch = i + 1 < len(body) and assigned(body[i + 1], "mtp_fetch")
            copy_gb = mtp_fetch and i + 2 < len(body) and assigned(body[i + 2], "copy_gb")
            split_disk.append(body[i:i + 3 + int(mtp_fetch) + int(copy_gb)])
    disk_digest = None
    if component_lane and split_disk:
        if len(split_disk) != 1:
            raise Incomplete("stock split disk estimate changed; review required")
        disk_digest = reviewed_hash(ast.Module(body=split_disk[0], type_ignores=[]))
        if disk_digest not in {DISK_0_2_2, DISK_0_2_3, DISK_0_2_10, DISK_0_2_11}:
            raise Incomplete("stock split disk estimate changed; review required")
        disk_nodes = split_disk[0]
    elif len(disk_nodes) != 1:
        raise Incomplete("stock disk estimate moved; review required")
    if component_lane:
        prep = [n for n in body if assigned(n, "prep_gb")]
        if (len(prep) != 1 or reviewed_hash(prep[0]) != PREP_DISK_0_2_1
                or (not split_disk and reviewed_hash(disk_nodes[0]) != DISK_0_2_1)):
            raise Incomplete("stock component disk estimate changed; review required")
        # The reviewed ready-pack condition is false in both GSQ lanes, so prepared_done never runs.
        exec(compile(ast.Module(body=prep, type_ignores=[]), "<stock-disk-choice>", "exec"), ns)
    # v0.1.40.1 counts existing pack/MTP files: a new profile has a fresh root, so both are absent; never probe disk.
    ns.update(to_fetch=spec["download_gb"], avx512=True, pack_bin=False, mtp_have=False)
    disk_choices = []
    if any(isinstance(n, ast.Name) and n.id == "q2_avx" for node in disk_nodes for n in ast.walk(node)):
        disk_choices = [n for n in body[:model_args_end] if assigned(n, "q2_avx")]
        if len(disk_choices) != 1:
            raise Incomplete("stock Q2 disk choice moved; review required")
        # Stock q2_avx combines model/family with the reviewed worst-case avx512=True; no ambient CPU flags or IO.
    if disk_digest in (DISK_0_2_10, DISK_0_2_11):
        if hasattr(ns["a"], "drafter"):
            raise Incomplete("planner passes --drafter to stock setup; unreviewed")
        margin, mtp_fetch, *rest = disk_nodes
        pure_exec([*disk_choices, margin], ns)
        scoped = ns | {"__builtins__": ns["__builtins__"] | {"getattr": getattr}}
        exec(compile(ast.Module(body=[mtp_fetch], type_ignores=[]), "<stock-mtp-fetch>", "exec"), scoped)
        ns["mtp_fetch"] = scoped["mtp_fetch"]
        pure_exec(rest, ns)
    else:
        pure_exec([*disk_choices, *disk_nodes], ns)
    path_flags = {"--pack", "--native", "--ple-gguf", "--expert-profile", "--mtp", "--native-dense-gguf"}
    flags, args = [], iter(cfg["args"])
    for arg in args:
        if arg in path_flags:
            next(args)
        else:
            flags.append(arg)
    streaming = "--kv-resident" in cfg["args"]
    kv_ram = ns["kv_ram_gb"] if streaming else 0
    arena = spec["arena_gb"] * (1e9 / 2**30 if terminal else 1)
    low_ram_below = arena + constants["LOW_RAM_HEADROOM_GB"]
    if low_ram == "on":
        # The same boundary stock low_ram_resident uses: only experts outside the GPU, plus stock's headroom.
        # Operational floors from the predecessor still apply in draft(); this does not claim measured RAM use.
        total = spec["arena_gb"] - ns["low_ram_gpu_gb"](model, vram, context, kv) + constants["LOW_RAM_HEADROOM_GB"]
        available = total + kv_ram
        total += kv_ram
    elif streaming:
        total = max(low_ram_below, spec["ram_gb"] + kv_ram + 1, need or 0)
        available = spec["ram_gb"] + kv_ram
    else:
        # Stock leaves KV in VRAM when its RAM test fails; that is not a degraded expert mode.
        # Keep the no-low-RAM and no-paging-warning boundaries, with the same headroom free at start.
        total = max(low_ram_below, spec["ram_gb"] - 4, need or 0)
        available = total
    budget_plan = None
    if budget_pro:
        # MODELS.ram_gb is the budget-mode minimum, not enough for the arena chosen here. Keep stock's
        # all-resident boundary at start too; a root must not silently become a lower-RAM budget install.
        resident_floor = spec["arena_gb"] / 1.073741824 + ns["UNSLOTH_RESIDENT_BESIDE_GB"]
        total, available = max(total, resident_floor), max(available, resident_floor)
    if budget_model and not budget_pro:
        # Setup subtracts the streamed KV and its OS/engine/file-cache reserve before rounding the budget.
        # Preserve that reserve at start too; counting only MODELS.ram_gb would understate a large budget.
        total = max(spec["ram_gb"] + kv_ram + (1 if streaming else 0),
                    ns["budget"] + ns["UNSLOTH_RAM_LEFT_GB"] + math.ceil(kv_ram))
        available = ns["budget"] + kv_ram + ns["UNSLOTH_RAM_LEFT_GB"]
        budget_plan = {"ram_gib": ram, "vram_gib": vram, "resident_budget_gib": ns["budget"],
                       "kv_ram_gb": kv_ram, "ram_headroom_gib": ns["UNSLOTH_RAM_LEFT_GB"],
                       "arena_gb": spec["arena_gb"]}
    extra_streamed_ram = (len(selected) * (parallel or 1) - 1) * kv_ram if selected and streaming else 0
    total += extra_streamed_ram
    available += extra_streamed_ram
    if selected:
        notes.append(f"Calculated conservative streamed-session RAM reservation: {extra_streamed_ram:g} GiB "
                     f"extra for {len(selected)} cards x {parallel or 1} slot(s); shared expert arena counted once. "
                     "Not measured; qualify against G21 observations.")
        if total > ram:
            raise Incomplete("planning RAM is below the calculated conservative multi-GPU requirement")
    requirements = [{"gpu_index": card["index"], "gpu_model": card["name"], "arch": card["arch"],
                     "pci_bus_id": card["pci_bus_id"], "min_gpu_vram_mib": card["vram_mib"],
                     "display_attached": card["display_attached"]} for card in selected]
    return {"setup_args": setup_args,
            "expected_engine_flags": flags, "model_name": cfg["model_name"], "config_keys": sorted(cfg),
            "stock_tips": stock_tips, "tips_ram": tips_ram,
            **({"setup_env": dict(cfg["env"])} if budget_pro else {}),
            "host": {"min_total_ram_gib": math.ceil(total),
                     "min_available_ram_gib_at_start": math.ceil(available),
                     "min_free_disk_gib": math.ceil(ns["need"] * 1e9 / 2**30),
                     "min_driver_major": constants["MIN_DRIVER"], **({"gpus": requirements} if selected else {})},
            "model_url": (f"{HF}/{nvfp4.REPOSITORY}/resolve/{nvfp4.REVISION}/" if local_fp4 else fam["hf"].format(q=model)),
            "model_files": list(checkpoint["files"]) if local_fp4 else model_files,
            **({"checkpoint": checkpoint, "model_format": nvfp4.FORMAT} if local_fp4 else {}),
            "model_hashes": fam.get("sha256", {}), "budget_plan": budget_plan,
            "thresholds": {"low_ram_below": low_ram_below,
                           "kv_streaming_from": ns.get("stream_need", spec["ram_gb"] + ns["kv_ram_gb"] + 1),
                           "arena_gb": spec["arena_gb"], "fresh_disk_gb": ns["need"],
                           **({"extra_streamed_session_ram_gib": extra_streamed_ram,
                               "streamed_session_count": len(selected) * (parallel or 1)} if selected else {})},
            **({"stock_default_recommendation": default_recommendation} if default_recommendation else {}),
            "notes": notes}


def kv_streaming_plans(source, **kw):
    """Off may change RAM floors and notes, but no other stock choice besides the --kv-resident pair."""
    off = stock_plan(source, kv_streaming="off", **kw)
    auto = stock_plan(source, kv_streaming="auto", **kw)
    flags = list(auto["expected_engine_flags"])
    if "--kv-resident" in flags:
        i = flags.index("--kv-resident")
        del flags[i:i + 2]
    if (off["expected_engine_flags"] != flags
            or any(off[key] != auto[key] for key in ("config_keys", "stock_tips", "model_files", "model_url"))):
        raise Incomplete("stock --kv-streaming off plans more than dropping --kv-resident; review required")
    return off, auto


def env_names(src, tag):
    """Inventory tracked text, using only read-only git show (not the checkout's working files)."""
    pending, files = [""], []
    while pending:
        folder = pending.pop()
        listing = git(src, "show", f"{tag}:{folder}").split("\n\n", 1)
        if len(listing) != 2:
            raise Incomplete("cannot inventory Strata tree")
        for name in listing[1].splitlines():
            path = folder + name
            if name.endswith("/"):
                pending.append(path)
            elif Path(name).suffix in (".py", ".cpp", ".cu", ".h", ".hpp", ".cuh", ".sh", ".bat"):
                files.append(f"{tag}:{path}")
    found = set()
    for start in range(0, len(files), 80):
        found.update(re.findall(r'["\'](STRATA_[A-Z][A-Z0-9_]*)["\']',
                                git(src, "show", *files[start:start + 80])))
    return found


def classified_routes():
    g = realhost_gates
    return {"GET": set(g.G13_PROTECTED_GET) | set(g.G13_PUBLIC_GET) | set(g.G13_PUBLIC_STATIC)
                   | set(g.G13_ABSENT_GET), "POST": set(g.G13_PROTECTED_POST) | set(g.G13_KEY_ONLY_POST),
            "OPTIONS": set()}


def checklist(src, old, new):
    version(old)
    version(new)
    snapshots = []
    for tag in (old, new):
        source = stock_file(src, tag, tag, "setup.py")
        setup_config_source = (stock_file(src, tag, tag, "strata_control/setup_config.py")
                               if release_version(tag) >= (0, 2, 13) else None)
        server = stock_file(src, tag, tag, "serve/server.py")
        if has_terminal_layout(tag):
            # server.py imports V1_V1_ALIASES from this module.
            server = stock_file(src, tag, tag, "serve/server_parts/base.py") + "\n" + server
        raw_routes = routes(server)
        classified = classified_routes()
        route_set = {m: sorted({p or "/" for p in ps}) for m, ps in raw_routes.items()}
        # Optional writes stay visible as well as the exact keys for our text-only NVIDIA configuration.
        optional = set()
        for node in ast.walk(ast.parse(source + "\n" + (setup_config_source or ""))):
            if (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Store)
                    and isinstance(node.value, ast.Name) and node.value.id == "cfg"
                    and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)):
                optional.add(node.slice.value)
        component_lane = tuple(literal_constants(source, ("MIN_ENGINE",))["MIN_ENGINE"]) >= (0, 1, 45)
        plan = stock_plan(source, family="coder", model="IQ1_M", context=131072,
                          ram=45 if component_lane else 64, vram=32000 / 1024 if component_lane else 24,
                          reviewed=False, setup_config_source=setup_config_source, strata_tag=tag)
        snapshots.append({"tag": tag, "constants": literal_constants(source, CONSTANTS),
                          "requirements_blob": git(src, "rev-parse", f"{tag}:{stock_relpath(tag, 'requirements.txt')}").strip(),
                          "generated_config_keys": plan["config_keys"],
                          "conditional_generated_config_keys": sorted(optional & {"layer_split", "parallel"}),
                          "other_config_writes": sorted(optional - GENERATED_CONFIG_KEYS - {"layer_split", "parallel"}),
                          "routes": route_set,
                          "unclassified_routes": {m: sorted(set(ps) - classified.get(m, set()))
                                                  for m, ps in route_set.items()
                                                  if m not in classified or set(ps) - classified[m]},
                          "env_names": sorted(env_names(src, tag))})
    before, after = snapshots
    changes = {key: {"before": before["constants"][key], "after": after["constants"][key]}
               for key in CONSTANTS if before["constants"][key] != after["constants"][key]}
    return {"pinned": before, "candidate": after, "changed_constants": changes,
            "requirements_unchanged": before["requirements_blob"] == after["requirements_blob"],
            "config_keys_changed": before["generated_config_keys"] != after["generated_config_keys"],
            "routes_changed": before["routes"] != after["routes"],
            # A route the pinned release serves that the candidate's census no longer finds: removed upstream, or
            # moved where the census cannot see it (v0.1.40.2's POST dispatch, until `routes` followed delegation).
            "lost_routes": {m: sorted(set(ps) - set(after["routes"].get(m, ())))
                            for m, ps in before["routes"].items() if set(ps) - set(after["routes"].get(m, ()))},
            "new_env_names": sorted(set(after["env_names"]) - set(before["env_names"])),
            "removed_env_names": sorted(set(before["env_names"]) - set(after["env_names"]))}


def item_state(item, kind):
    if not isinstance(item, dict) or item.get("state") not in ("open", "closed"):
        raise Incomplete("tracked item state missing")
    if kind == "pulls":
        if type(item.get("merged")) is not bool:
            raise Incomplete("tracked PR merge status missing")
        if item["merged"]:
            return "merged"
        if item["state"] == "closed":
            return "closed-unmerged (check maintainer commit)"
    return item["state"]


def candidate_report(api, root, predecessor, *, strata_tag, strata_src,
                     platform="windows-x86_64", backend="cuda", variant=None, downloads=None):
    """One selected release versus an immutable predecessor pin, without global news/issue requests."""
    if not predecessor or not strata_src:
        raise Incomplete("--candidate-only requires --from and --strata-src")
    original = load(predecessor)
    pinned = original.data["strata"]
    if git(strata_src, "rev-parse", f"{pinned['tag']}^{{commit}}").strip() != pinned["commit"]:
        raise Incomplete("local predecessor tag differs from the profile's immutable pin")
    snapshot, engine_snapshot, selected = _strata_release_assets(
        api, strata_tag, platform=platform, backend=backend, variant=variant, downloads=downloads, candidate_only=True)
    if git(strata_src, "rev-parse", f"{strata_tag}^{{commit}}").strip() != snapshot["peeled_commit"]:
        raise Incomplete("local candidate tag differs from live GitHub commit")
    _check_frozen_strata_releases(root, snapshot, engine_snapshot)
    engine = artifact_pin(engine_snapshot, selected["engine"])
    changes = checklist(strata_src, pinned["tag"], strata_tag)
    component_check = _component_engine_checklist(strata_src, strata_tag, snapshot["peeled_commit"],
                                                 selected=selected["engine"])
    if component_check is not None:
        changes["component_engine"] = component_check
    groups = engine_env_groups(pinned["engine_env"], pinned["engine_version"]) if "engine_env" in pinned else frozenset()
    since_0222 = release_version(strata_tag) >= (0, 2, 22)
    sm86 = ({"sm86_vram_mib": min(card["min_gpu_vram_mib"] for card in original.gpu_requirements)}
            if since_0222 and "sm86_table" in groups else {})
    server_review = source_server_review(strata_src, snapshot["peeled_commit"],
                                         selected.get("component_version", strata_tag.removeprefix("v")), groups,
                                         strata_tag=strata_tag, **sm86)
    if changes["lost_routes"]:
        raise Incomplete("route census lost routes the pinned release serves; review required")
    news = version(strata_tag) > version(pinned["tag"])
    state = "update" if news else "no_update"
    return {"schema_version": 1, "scope": "candidate", "complete": True, "news": news, "state": state,
            "exit_code": 3 if news else 0, "tracked": [], "errors": [],
            "predecessor": {"profile_id": original.id, "fingerprint": original.fingerprint,
                            "tag": pinned["tag"], "peeled_commit": pinned["commit"]},
            "source_release": snapshot, "assets": selected, "engine_artifact": engine, "checklist": changes,
            **({"engine_source_release": engine_snapshot} if engine_snapshot is not snapshot else {}),
            **({"server_review": server_review} if server_review is not None else {}),
            "releases": {"strata": {"state": state, "pinned": pinned["tag"], "skipped": [],
                                   "newer": [{"tag": strata_tag, "published_at": snapshot.get("published_at"),
                                              "url": f"https://github.com/{REPOS['strata']}/releases/tag/{strata_tag}"}]
                                            if news else []}}}


def report(api, root, watch, *, strata_src=None, pinned_tag=None, strata_tag=None):
    result = {"schema_version": 1, "complete": True, "news": False, "releases": {}, "tracked": [], "errors": []}
    def incomplete(where, exc):
        result["complete"] = False
        result["errors"].append(f"{where}: {exc}")
        if where in REPOS:
            result["releases"][where] = {"state": "unavailable", "reason": str(exc)}
    pins = {}
    try:
        profiles = []
        for path in sorted((root / "profiles").glob("*.json")):
            # Profile status is an immutable draft identity even after qualification.
            # Only the release manifest establishes qualification; a newer draft is not a baseline.
            try:
                manifest_text = (root / "releases" / path.stem / "manifest.json").read_text()
            except FileNotFoundError:
                continue
            manifest = json.loads(manifest_text)
            if not isinstance(manifest, dict):
                raise Incomplete("release manifest unavailable")
            if manifest.get("status") == "qualified":
                profiles.append(json.loads(path.read_text()))
        if not profiles:
            raise Incomplete("no qualified release manifests")
        for component in REPOS:
            pins[component] = max((p[component]["tag"] for p in profiles
                                   if not prerelease_tag(p[component]["tag"])), key=version)
    except (OSError, ValueError, KeyError) as exc:
        incomplete("profiles", type(exc).__name__)
    strata_rows = []
    for component, repo in REPOS.items():
        try:
            if component not in pins:
                raise Incomplete("no pinned tag")
            rows = api.pages(f"{GITHUB}/repos/{repo}/releases?per_page=100")
            if component == "strata":
                strata_rows = rows
            newer, skipped = [], []
            for row in rows:
                if (not isinstance(row, dict) or not isinstance(row.get("tag_name"), str)
                        or type(row.get("draft")) is not bool or type(row.get("prerelease")) is not bool):
                    raise Incomplete("release metadata missing")
                if row["draft"] or row["prerelease"] or prerelease_tag(row["tag_name"]):
                    skipped.append({"tag": row["tag_name"], "reason": "draft" if row["draft"] else "prerelease"})
                    continue
                if (not isinstance(row.get("published_at"), str) or not row["published_at"]
                        or not isinstance(row.get("html_url"), str) or not row["html_url"]):
                    raise Incomplete("release publication metadata missing")
                if version(row["tag_name"]) > version(pins[component]):
                    newer.append({"tag": row["tag_name"], "url": row.get("html_url"),
                                  "published_at": row.get("published_at")})
            result["releases"][component] = {
                "state": "update" if newer else "no_update", "pinned": pins[component],
                "newer": sorted(newer, key=lambda r: version(r["tag"])), "skipped": skipped,
            }
            result["news"] |= bool(newer)
        except RateLimited:
            raise
        except (Incomplete, KeyError, TypeError) as exc:
            incomplete(component, exc)
    for entry in watch["tracked"]:
        try:
            repo, kind, number = entry["repository"], entry["kind"], entry["number"]
            if repo not in REPOS.values() or kind not in ("issues", "pulls") or type(number) is not int:
                raise Incomplete("invalid tracked item")
            item, _ = api.get(f"{GITHUB}/repos/{repo}/{kind}/{number}")
            state = item_state(item, kind)
            changed = state != entry["state"]
            result["tracked"].append({**entry, "state": state, "changed": changed,
                                      "url": f"https://github.com/{repo}/{kind.replace('pulls', 'pull')}/{number}"})
            result["news"] |= changed
        except RateLimited:
            raise
        except (Incomplete, KeyError, TypeError) as exc:
            incomplete("tracked item", exc)
    if strata_src:
        try:
            old = pinned_tag or pins["strata"]
            newer = result["releases"].get("strata", {}).get("newer", [])
            new = strata_tag or (newer[-1]["tag"] if newer else old)
            result["checklist"] = checklist(strata_src, old, new)
            assets = next((row.get("assets") or () for row in strata_rows
                           if isinstance(row, dict) and row.get("tag_name") == new), ())
            if (new.removeprefix("v"), Q4LITE_FORMAT.component_id) in COMPONENT_ENGINE_SOURCE_REVIEWS:
                qwen4_check = _component_engine_checklist(strata_src, new, assets=assets,
                                                         component_id=Q4LITE_FORMAT.component_id)
                if qwen4_check is not None:
                    result["checklist"]["qwen4_component_engine"] = qwen4_check
            component_check = _component_engine_checklist(strata_src, new, assets=assets)
            if component_check is not None:
                result["checklist"]["component_engine"] = component_check
            if result["checklist"]["lost_routes"]:
                raise Incomplete("route census lost routes the pinned release serves; review required")
        except (Incomplete, KeyError, ValueError, TypeError, NameError, StopIteration) as exc:
            incomplete("checklist", exc)
    result["exit_code"] = 4 if not result["complete"] else 3 if result["news"] else 0
    result["state"] = "unavailable" if not result["complete"] else "update" if result["news"] else "no_update"
    return result


def hf_files(api, plan):
    match = re.fullmatch(r"https://huggingface.co/(.+)/resolve/([0-9a-f]{40})/(.*)", plan["model_url"])
    if not match:
        raise Incomplete("stock model URL is not pinned")
    repo, revision, folder = match.groups()
    if plan.get("model_format") == nvfp4.FORMAT:
        metadata, _ = api.get(f"{HF}/api/models/{repo}/revision/{revision}?blobs=true")
        if metadata.get("sha") != revision:
            raise Incomplete("NVFP4 checkpoint revision cannot be resolved")
        siblings = {row["rfilename"]: row for row in metadata.get("siblings", [])}
        files = []
        for path, (_, size, digest) in plan["checkpoint"]["files"].items():
            row = siblings.get(path, {})
            lfs = row.get("lfs")
            if (row.get("size") != size
                    or (path.endswith(".safetensors") or lfs is not None)
                    and (not isinstance(lfs, dict) or lfs.get("sha256") != digest)):
                raise Incomplete("NVFP4 checkpoint differs from stock pinned file table")
            files.append({"path": path, "bytes": size, "sha256": digest,
                          "sha256_source": "Reviewed stock NVFP4-QAD file table; sizes cross-checked at pinned HF revision; tensor LFS digests required and matched"})
        return repo, revision, files
    rows = api.pages(f"{HF}/api/models/{repo}/tree/{revision}/{folder.rstrip('/')}?limit=100")
    files = []
    for name in plan["model_files"]:
        path = folder + name
        matches = [r for r in rows if r.get("path") == path]
        if len(matches) != 1:
            raise Incomplete("pinned model shard missing or duplicated")
        row = matches[0]
        lfs = row.get("lfs", {})
        if (not SHA256.fullmatch(str(lfs.get("oid", ""))) or type(row.get("size")) is not int
                or row["size"] <= 0 or lfs.get("size") != row["size"]):
            raise Incomplete("pinned model shard has no complete LFS pin")
        provenance = "Hugging Face LFS object id at the pinned revision"
        if plan.get("model_hashes"):
            if plan["model_hashes"].get(name) != (row["size"], lfs["oid"]):
                raise Incomplete("stock setup shard size/SHA-256 differs from pinned Hugging Face LFS metadata")
            provenance = "Stock setup.py UNSLOTH_SHARDS, cross-checked against " + provenance
        files.append({"path": path, "bytes": row["size"], "sha256": lfs["oid"], "sha256_source": provenance})
    return repo, revision, files


# Whole-module offline orchestration reviews; v0.2.12 adds acquisition paths we never invoke.
DRAFTING_FETCH_REVIEWS = {
    "0.2.10": "687d5b83f06eec323956b372ccf6f500daee14cf395aa3b16678530e00b99a23",
    "0.2.11": "687d5b83f06eec323956b372ccf6f500daee14cf395aa3b16678530e00b99a23",
    "0.2.12": "311f51ec36b01ee830c562a3d0b9f018de963fd1af933b050d13557230e4ddfa",
    "0.2.13": "feee8d364e1aa16caa18202fbc9898087e35afbc814f2d1d7cd9fd373af34fa3",
    "0.2.16": "340c0af7d624d0a994b276341e70b17bb2ce4402f06921ee4968ff480f89e5a8",
    "0.2.22": "4664a6a1e958d02cc9495d3d6bfc18260b5732f79a0c2d4079f60e3f32d56054",
    "0.2.23": "4664a6a1e958d02cc9495d3d6bfc18260b5732f79a0c2d4079f60e3f32d56054",
    "0.2.27": "93f9bb51cd1734dc19ec1f685104a53cc3948c6824d06401e2262febbe0f1b3f",
}
# Install's packer is unchanged at v0.2.10 through v0.2.13.
DFLASH2_PACK_TOOL_0_2_10 = "57ac7a9d4d2132714cd022e7b38bc69cec390a62b76147f7e685e22ce73ba05b"
DFLASH2_PACK_TOOL_0_2_16 = "4480e1982b497123c58a2de4fca2cff4a03f34c3ce259d754062aeb3fbc15388"
_DFLASH2_ARCHIVE_MARKERS = (dflash2.MARK_ON, dflash2.MARK_VOCAB, dflash2.MARK_SELQ4)


def dflash2_pins(api, strata_src, commit, engine_archive, engine_pin, *, server_key, strata_tag, marker_counts=None):
    """Bind stock's constants, HF revision metadata, shipped vocabulary and engine capabilities without executing."""
    fetch_digest = DRAFTING_FETCH_REVIEWS.get(server_key)
    if fetch_digest is None:
        raise Incomplete(f"no reviewed drafting_fetch digest for {server_key}")
    reviewed = {
        **dict(SERVER_REVIEWS[server_key]["modules"].values()),
        "strata_control/drafting_fetch.py": fetch_digest,
        "tools/dflash2_pack.py": (DFLASH2_PACK_TOOL_0_2_16 if release_version(server_key) >= (0, 2, 16)
                                 else DFLASH2_PACK_TOOL_0_2_10),
    }
    # vram_fit and draft_layer are already reviewed by source_server_review; this boundary owns the drafter inputs.
    paths = ("strata_control/drafting.py", "strata_control/drafting_fetch.py", "tools/dflash2_pack.py")
    sources = {path: stock_file(strata_src, commit, strata_tag, path) for path in paths}
    for path, source in sources.items():
        if reviewed_hash(ast.parse(source)) != reviewed[path]:
            raise Incomplete(f"stock DFlash2 module changed: {path}; review required")
    names = ("REPO", "REVISION", "LICENSE", "FILES", "PACK_NAME", "PACK_BYTES", "PACK_SHA256",
             "CONVERTED_NAME", "CONVERTED_BYTES", "CONVERTED_SHA256", "VOCAB_NAME", "FOLDER")
    stock = literal_constants(sources[paths[0]], names)
    if stock != {name: getattr(dflash2, name) for name in names}:
        raise Incomplete("stock DFlash2 constants differ from the admitted pins")
    metadata, _ = api.get(f"{HF}/api/models/{dflash2.REPO}/revision/{dflash2.REVISION}?blobs=true")
    if (not isinstance(metadata, dict) or metadata.get("sha") != dflash2.REVISION
            or (metadata.get("cardData") or {}).get("license") != "apache-2.0"):
        raise Incomplete("DFlash2 HF revision or license differs from stock")
    rows = metadata.get("siblings") or []
    files = []
    for path, size, sha in dflash2.FILES:
        matches = [row for row in rows if row.get("rfilename") == path]
        if len(matches) != 1:
            raise Incomplete("DFlash2 HF source file missing or duplicated")
        row = matches[0]
        lfs = row.get("lfs")
        if row.get("size") != size or (path.endswith(".safetensors") or lfs is not None) and (
                not isinstance(lfs, dict) or lfs.get("sha256") != sha or lfs.get("size") != size):
            raise Incomplete("DFlash2 HF source size or LFS SHA-256 differs from stock")
        files.append({"path": path, "bytes": size, "sha256": sha,
                      "sha256_source": f"Stock {strata_tag} drafting.FILES; size and tensor LFS SHA-256 cross-checked at pinned HF revision"})
    vocab = stock_file(strata_src, commit, strata_tag, "data/draft_vocab.bin", binary=True)
    markers = (archive_markers(Path(engine_archive), engine_pin, _DFLASH2_ARCHIVE_MARKERS)
               if marker_counts is None else {m: marker_counts[m.decode("ascii")] for m in _DFLASH2_ARCHIVE_MARKERS})
    if not markers[dflash2.MARK_ON] or not markers[dflash2.MARK_VOCAB]:
        raise Incomplete("pinned engine lacks the reviewed DFlash2 serve/vocab-file markers")
    return {"repository": dflash2.REPO, "revision": dflash2.REVISION, "license": dflash2.LICENSE,
            "kind": "locally-packed", "files": files, "packs": copy.deepcopy(dflash2.PACKS),
            "runtime_pack": "selq4" if markers[dflash2.MARK_SELQ4] else "q4_0", "vocab_sha256": sha256_bytes(vocab)}


def dflash2_tuned_pin(snapshot, strata_src, commit, *, strata_tag):
    """Cross-check the reviewed tuned literals, frozen release inventory and shipped licences."""
    names = ("TUNED_NAME", "TUNED_BYTES", "TUNED_SHA256", "TUNED_BASE", "TUNED_LICENCE_FOLDER")
    stock = literal_constants(stock_file(strata_src, commit, strata_tag, "strata_control/drafting.py"), names)
    expected = {name: getattr(dflash2, name) for name in names[:-1]}
    expected["TUNED_LICENCE_FOLDER"] = dflash2.TUNED_LICENSE_FOLDER
    if stock != expected:
        raise Incomplete("stock tuned DFlash2 constants differ from the admitted pins")
    url = f"https://github.com/{dflash2.TUNED_REPOSITORY}/releases/download/{strata_tag}/{dflash2.TUNED_NAME}"
    matches = [asset for asset in snapshot["assets"] if asset["name"] == dflash2.TUNED_NAME]
    downloads = snapshot.get("provenance") == "github-release-downloads"
    if len(matches) != 1:
        raise Incomplete("tuned DFlash2 release asset missing, duplicated or differs from stock's pin")
    asset = matches[0]
    size = asset.get("bytes")
    if (asset.get("sha256") != dflash2.TUNED_SHA256 or asset.get("url") != url
            or (size != dflash2.TUNED_BYTES if type(size) is int else not (downloads and size is None))):
        raise Incomplete("tuned DFlash2 release asset missing, duplicated or differs from stock's pin")
    digests = dflash2.tuned_license_sha256(strata_tag)
    for src, dest in dflash2.TUNED_LICENSE.items():
        content = stock_file(strata_src, commit, strata_tag, f"{dflash2.TUNED_LICENSE_FOLDER}/{src}", binary=True)
        if sha256_bytes(content) != digests[dest]:
            raise Incomplete("stock tuned DFlash2 licence SHA-256 differs from the admitted pin")
        if src == "NOTICE.md" and any(value.encode() not in content for value in (dflash2.TUNED_SHA256, dflash2.REVISION)):
            raise Incomplete("stock tuned DFlash2 NOTICE lacks the pack SHA-256 or base revision")
    provenance = (f"SHA256SUMS.txt of the {strata_tag} release" if downloads else
                  f"GitHub release asset digest of the {strata_tag} release")
    return {"tag": strata_tag, "url": url, "file": dflash2.TUNED_NAME, "bytes": dflash2.TUNED_BYTES,
            "sha256": dflash2.TUNED_SHA256,
            "sha256_source": f"Stock {strata_tag} drafting.TUNED_NAME/TUNED_BYTES/TUNED_SHA256; {provenance}",
            "license": dflash2.LICENSE, "base": dflash2.TUNED_BASE,
            "license_files": digests}


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def mtp_pin(source):
    """Read both stock layouts: the earlier literal fallback and the later named pin/hash table."""
    assignments = {n.targets[0].id: n.value for n in ast.parse(source).body
                   if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    pin = assignments.get("PINNED_REVISION")
    if pin is None:
        revision = assignments.get("REVISION")
        if not isinstance(revision, ast.BoolOp) or not isinstance(revision.op, ast.Or):
            raise Incomplete("stock MTP revision is not pinned")
        pin = revision.values[-1]
    revision = ast.literal_eval(pin)
    if not isinstance(revision, str) or not SHA40.fullmatch(revision):
        raise Incomplete("stock MTP revision is not immutable")
    return revision, ast.literal_eval(assignments["SHA256"]) if "SHA256" in assignments else None


def calibrated_flags(flags, settings):
    """Stock calibrate.apply on an engine argv: each DEFAULTS flag removed, then appended with its kept or default
    value (None: no flag)."""
    out = list(flags)
    for flag, default in CALIBRATION_DEFAULTS.items():
        if flag in out:
            i = out.index(flag)
            del out[i:i + 2]
        value = settings.get(flag, default)
        if value is not None:
            out += [flag, value]
    return out


def tipped_flags(flags, tips):
    """The engine argv with stock setup's printed recommendations added as its tips say: a flag's value replaced, or the
    flag appended. None pins a valueless engine flag."""
    out = list(flags)
    for flag, value in tips.items():
        if value is None:
            if flag not in out:
                out.append(flag)
        elif flag in out[:-1]:
            out[out.index(flag) + 1] = value
        else:
            out += [flag, value]
    return out


def drafting_conflicts(*, drafting: str | None, version: tuple[int, ...] | None, component: bool,
                       multi_input: bool, parallel: int | None, pipeline_windows: int | None,
                       batch_mtp: bool | None, calibration: bool, tuned: bool = False) -> str | None:
    """Refuse incompatible named-drafter choices before planning or writing a draft."""
    if tuned:
        if drafting != "dflash2":
            return ("model.dflash2_source.tuned: requires strata.drafting dflash2 "
                    "(drop it with --dflash2-pack stock)")
        if version is None or version < dflash2.TUNED_SINCE:
            return "model.dflash2_source.tuned: requires engine 0.1.58 or newer (stock v0.2.12 tuned pack)"
        if multi_input:
            return "model.dflash2_source.tuned: stock never uses the tuned pack on several cards"
    if drafting is None:
        return None
    if drafting != "dflash2" or version is None or version < DRAFTING_SINCE or not component:
        return "strata.drafting: explicit dflash2 requires a reviewed 0.1.56+ component engine"
    if pipeline_windows is not None or batch_mtp is not None or calibration:
        return "strata.drafting: pipeline windows, batch MTP and calibration are incompatible"
    if parallel is not None and (version < DRAFTING_SLOTS_SINCE or multi_input):
        return "strata.drafting: batch slots need engine 0.1.57+ per-slot DFlash2 drafters on one card"
    return None


def engine_defaults_note(engine_version: str | None, *, multi_gpu: bool, ple_io: str | None,
                         parallel: int | None = None, pipeline_windows: int | None = None,
                         engine_env_groups=frozenset(), drafting_reason: str | None = None) -> str | None:
    """Describe reviewed stock defaults, distinguishing complete groups explicitly pinned through config env."""
    if engine_version == "0.1.52":
        note = ("Stock engine 0.1.52 defaults: int8 prompt attention on these CUDA cards; "
                + ("its automatic RAM PLE residency is replaced by the pinned --ple-io direct reads."
                   if ple_io is not None else
                   "automatic RAM PLE residency only when table, expert arena and headroom fit."))
    elif engine_version in ("0.1.54", "0.1.55", "0.1.56", "0.1.57", "0.1.58", "0.1.59"):
        newer = engine_version in ("0.1.55", "0.1.56", "0.1.57", "0.1.58", "0.1.59")
        note = (f"Stock engine {engine_version} defaults: int8 prompt attention on these CUDA cards; "
                "tool-call recovery for declared tools is on by default (no tool_call_recovery key is written "
                "or pinned), alongside always-on quoted-call, missing-function-closer, lenient non-string JSON "
                "argument and stray-think-closer repairs"
                + ("; calls inside fenced or indented code stay text (Strata#4702, #4703) and tools the "
                   "conversation already called count as declared (Strata#4663)" if newer else "")
                + ". The automatic expert cache keeps about 256 MiB more "
                "VRAM free (Strata#4474). With pinned batch slots, conversation parking keeps the shared prefix "
                "(Strata#4420). "
                + ("The pinned --ple-io direct reads replace automatic RAM PLE residency; the residency policy "
                   "and its Strata#4518 lock release do not apply."
                   if ple_io == "direct" else
                   "Automatic RAM PLE residency applies only when table, expert arena and headroom fit; the PLE "
                   "table lock is given back when it would starve the automatic conversation cache "
                   "(Strata#4518), with Windows commit headroom unmeasured.")
                + (" Stock's Linux-only parallel-slot and GDN tensor-core prompt defaults do not apply on Windows."
                   if newer and not engine_env_groups else ""))
    else:
        return None
    if engine_version in ("0.1.56", "0.1.57", "0.1.58", "0.1.59"):
        note += (" The engine owns the all-experts-resident no-slot-loan default "
                 "(STRATA_PF_W16_CACHE_MIB and STRATA_AUTO_NOBORROW are unpinned). Penalties count the reply "
                 "(Strata#4590); Windows reports inherited low disk priority (Strata#4733); short arena RAM "
                 "can fall back to file reads (Strata#4846), which start verification refuses.")
        if drafting_reason is not None:
            note += " Stock drafting Auto keeps the MTP: " + drafting_reason + "."
    if engine_version == "0.1.56":
        note += " The FP16 weight cache is off by default; no FP16 cache switch is pinned."
    if engine_version in ("0.1.57", "0.1.58", "0.1.59"):
        if multi_gpu:
            note += (" A layer split keeps 8192-token chunks; each stage refines its PCIe/CPU miss share. "
                     "Later stages keep 256 MiB for late allocations, and more on DFlash2's last stage. "
                     "Start verification refuses the split spill walk.")
        else:
            note += (" Bare --prefill auto may take 32768-token chunks; a RAM guard steps the ceiling to "
                     "16384 or 8192. STRATA_NV_CHUNK remains unpinned.")
        note += (" K-quant MMQ prompt kernels are the default for K-quant experts only. An Auto start short "
                 "of GPU memory is retried with no drafter, which start verification refuses. Stream writes "
                 "have a 60 s timeout. The automatic FP16 weight cache is Linux-only.")
    if engine_version == "0.1.59":
        note += (" A single CUDA sm_120 card with at least 48 GB and 12000 estimated expert slots uses "
                 "DFlash2 window 8; the tuned IQ3_S pack uses confidence 0.55 there, otherwise resident "
                 "confidence stays 0.35. The parallel-slot and GDN stacks are now Linux-only engine defaults, "
                 "not server defaults; Windows still needs the explicit config env pins. CUDA HC_Q8 is now "
                 "the engine's default for UD GGUFs with Q8_0 hyper-connections, not setup env. Control "
                 "refuses an unknown tokenizer pre type. The arena RAM fallback line also reaches stdout "
                 "in serve mode and remains a start refusal. The reviewed spec_cost opt-in group is "
                 "available on one sm_120 MTP card with no batch slots; qsa_split_attn is available on "
                 "CUDA sm_80–sm_89 cards with int8 KV and no batch slots.")
    if engine_env_groups:
        owner = "the engine's" if engine_version == "0.1.59" else "stock's"
        descriptions = {"parallel_stack": owner + " Linux parallel-slot defaults",
                        "gdn_stack": owner + " Linux GDN tensor-core prompt defaults",
                        "sm86_table": "the engine's RTX 3090 (sm_86) defaults it skips on this mixed pair, Strata#3313",
                        "select_two_pass": "stock's opt-in exact two-pass QSA block selection for long prompts "
                                           "(STRATA_SELECT_TWO_PASS=1)",
                        "iq4nl_w4a8": "stock's opt-in int8 tensor-core IQ4_NL down products on the RTX 3090 "
                                      "stage's MMQ layers (STRATA_IQ4_W4A8=2)",
                        "spec_cost": "stock's sm_121 cost-aware MTP chain/window (STRATA_SPEC_COST=1), "
                                     "opt-in on one sm_120 MTP card, one request; every draft is verified",
                        "qsa_split_attn": "stock's QSA split decode attention (STRATA_QSA_SPLIT_ATTN=1), "
                                          "CUDA sm_80–sm_89, int8 KV, long prompts and one request; "
                                          "rounding-level output change, with layer split, streamed KV and DFlash2 allowed"}
        note += " This profile pins " + "; ".join(descriptions[group] for group in sorted(engine_env_groups)) + " through the config's env."
    if multi_gpu:
        note += (" Eligible split prompts use layer-major prefill; the Ada card uses the new MMVQ row "
                 "tables. Pipelined batch groups are the two-card default only with batch slots enabled; "
                 + (f"this profile pins {parallel} batch slots." if parallel is not None else
                    "this profile keeps slots off."))
        if pipeline_windows is not None:
            note += f" It separately pins --pipeline-windows {pipeline_windows}."
    else:
        note += (" These SM120 cards use the wide-up and stream-split hyper-connection reads"
                 + (", now with exact 5-8 token decode kernels" if engine_version in ("0.1.55", "0.1.56", "0.1.57", "0.1.58", "0.1.59") else "")
                 + "; single-card layer-major prefill stays off.")
    return note


def requirement_marker(marker, python, platform):
    """Only the marker forms stock requirements.txt uses: python_version >=/==/< "X.Y" and sys_platform == "name"."""
    match = re.fullmatch(r'python_version\s*(>=|==|<)\s*"(\d+)\.(\d+)"', marker)
    if match:
        want = (int(match[2]), int(match[3]))
        return {">=": python >= want, "==": python == want, "<": python < want}[match[1]]
    match = re.fullmatch(r'sys_platform\s*==\s*"([a-z0-9]+)"', marker)
    if match:
        return platform == match[1]
    raise Incomplete(f"unreviewed requirement marker: {marker}")


def requirement_pins(lines, *, python=(3, 13), platform="win32"):
    """The exact `name==version` pins a requirements file installs on one interpreter and platform."""
    pins = {}
    for raw in lines:
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        spec, _, marker = (part.strip() for part in line.partition(";"))
        match = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([0-9][A-Za-z0-9.+!-]*)", spec)
        if match is None:
            raise Incomplete(f"stock requirement is not one exact pin: {line}")
        if marker and not requirement_marker(marker, python, platform):
            continue
        name = re.sub(r"[-_.]+", "-", match[1]).lower()
        if name in pins:
            raise Incomplete(f"stock requirements pin {name} twice for one interpreter")
        pins[name] = match[2]
    return pins


def lock_pins(text):
    """A Python lock's pins: every non-comment line is exactly one wheel with one SHA-256."""
    pins = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([a-z0-9][a-z0-9-]*)==(\S+) --hash=sha256:[0-9a-f]{64}", line)
        if match is None or match[1] in pins:
            raise Incomplete("Python lock line is not one exact hash-locked wheel")
        pins[match[1]] = match[2]
    return pins


def dependency_review(src, old, candidate, constants, prior, *, new_lock=None, source=None, prior_source=None,
                      old_tag="", candidate_tag=""):
    """v0.2.1 moved only cmake/ninja to build requirements; the unchanged lock remains a verified superset.
    v0.2.3 changed requirements.txt (certifi, truststore): `new_lock` = (path, text, python) must pin exactly the
    candidate's requirements and CUDA_WHEELS for that CPython on Windows, nothing more or less.
    v0.2.7 native setup also consumes requirements-monitor.txt; its reviewed textual closure must be locked."""
    for key in (("CUDA_WHEELS",) if has_terminal_layout(candidate_tag) else ("CUDA_WHEELS", "LLAMA_CPP_COMMIT")):
        if constants[key] != prior[key]:
            raise Incomplete(f"{key} changed: cannot reuse predecessor dependency pins")
    before = stock_file(src, old, old_tag, "requirements.txt")
    after = stock_file(src, candidate, candidate_tag, "requirements.txt")
    consumed, transitive = [], []
    for revision, tag, text, setup_source in ((old, old_tag, before, prior_source), (candidate, candidate_tag, after, source)):
        tree = ast.parse(setup_source) if setup_source is not None else ast.Module(body=[], type_ignores=[])
        runtime = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "runtime_packages"), None)
        if runtime is None and any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                                   and n.func.id == "runtime_packages" for n in ast.walk(tree)):
            raise Incomplete("stock runtime_packages helper is missing; review required")
        closure = {}
        if runtime is not None:
            for name, expected_hash in RUNTIME_INPUTS_0_2_7.items():
                node = next((n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name == name)
                             or assigned(n, name)), None)
                if node is None or reviewed_hash(node) != expected_hash:
                    raise Incomplete(f"stock runtime input {name} changed; review required")
            main = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main"), None)
            calls = [n for n in main.body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                     and isinstance(n.value.func, ast.Name) and n.value.func.id == "pip_install"] if main else []
            if len(calls) != 1 or reviewed_hash(calls[0]) != RUNTIME_CALL_0_2_7:
                raise Incomplete("stock native runtime package call changed; review required")
            monitor = stock_file(src, revision, tag, "requirements-monitor.txt")
            if requirement_pins(monitor.splitlines()) != {"textual": "8.2.8"}:
                raise Incomplete("stock monitor requirements changed; review its dependency closure")
            text += "\n" + monitor
            closure = RUNTIME_TRANSITIVE_0_2_7
        consumed.append(text)
        transitive.append(closure)
    before, after = consumed
    def requirements(text):
        return [req for line in text.splitlines() if (req := line.partition("#")[0].strip())]
    old_lines, new_lines = requirements(before), requirements(after)
    if constants["PY_PACKAGES"] == prior["PY_PACKAGES"] and old_lines == new_lines and transitive[0] == transitive[1]:
        if new_lock is not None:
            raise Incomplete("runtime requirements are unchanged: keep the predecessor's Python lock")
        return {"status": "unchanged", "lock": "unchanged predecessor bytes and sha256"}
    if constants["PY_PACKAGES"] == prior["PY_PACKAGES"]:
        if new_lock is None:
            changed = "runtime_packages() consumed requirements changed" if transitive[0] != transitive[1] else "requirements.txt changed"
            raise Incomplete(changed + ": resolve a new lock separately and pass --python-lock")
        path, text, version = new_lock
        python = tuple(int(n) for n in version.split("."))
        if transitive[1] and python != (3, 13):
            raise Incomplete("stock monitor dependency closure is reviewed only for CPython 3.13 on Windows")
        expected = requirement_pins(after.splitlines(), python=python)
        if any(name in expected and expected[name] != pin for name, pin in transitive[1].items()):
            raise Incomplete("stock runtime requirements conflict with the reviewed monitor dependency closure")
        expected.update(transitive[1])
        cuda = requirement_pins(constants["CUDA_WHEELS"], python=python)
        if set(expected) & set(cuda):
            raise Incomplete("stock requirements.txt and CUDA_WHEELS pin the same package")
        if lock_pins(text) != expected | cuda:
            raise Incomplete(f"{path} does not pin exactly stock runtime requirements, reviewed transitive pins and CUDA_WHEELS "
                             f"for CPython {version} on Windows")
        prior_pins = requirement_pins(before.splitlines(), python=python)
        prior_pins.update(transitive[0])
        return {"status": "new-lock", "lock": path, "pins": len(expected | cuda),
                "added": sorted(f"{n}=={v}" for n, v in expected.items() if n not in prior_pins),
                "removed": sorted(f"{n}=={v}" for n, v in prior_pins.items() if n not in expected),
                "changed": sorted(f"{n} {prior_pins[n]} -> {v}" for n, v in expected.items()
                                  if n in prior_pins and prior_pins[n] != v),
                **({"transitive_pins": dict(transitive[1])} if transitive[1] else {}),
                "note": "CUDA_WHEELS, LLAMA_CPP_COMMIT and PY_PACKAGES unchanged; the lock pins exactly the "
                        "candidate's consumed runtime requirements, reviewed transitive closure and CUDA_WHEELS."}
    if new_lock is not None:
        raise Incomplete("--python-lock is reviewed only for a requirements.txt change with unchanged PY_PACKAGES")
    removed = {"cmake", "ninja"}
    if (any(prior["PY_PACKAGES"].count(name) != 1 for name in removed)
            or constants["PY_PACKAGES"] != [name for name in prior["PY_PACKAGES"] if name not in removed]):
        raise Incomplete("PY_PACKAGES changed beyond removal of exactly cmake and ninja")
    build_lines = [line for line in old_lines if re.fullmatch(r"(?:cmake|ninja)==[0-9][A-Za-z0-9.+-]*", line)]
    if ({line.split("==")[0] for line in build_lines} != removed or len(build_lines) != 2
            or new_lines != [line for line in old_lines if line not in build_lines]
            or sorted(requirements(stock_file(src, candidate, candidate_tag, "requirements-build.txt"))) != sorted(build_lines)):
        raise Incomplete("requirements changed beyond moving the same cmake/ninja pins to requirements-build.txt")
    return {"status": "verified-superset", "removed_runtime_packages": sorted(removed),
            "build_requirements": build_lines, "lock": "unchanged predecessor bytes and sha256",
            "note": "CUDA_WHEELS and LLAMA_CPP_COMMIT unchanged; only cmake/ninja moved to build requirements."}


# The complete stock printf format keeps the version in the same printable run as INFO logit_bias=1.
_COMPONENT_ENGINE_INFO = (
    "INFO logit_bias=1 context=%lld kv=%s kv_resident=%lld expert_slots=%lld experts=%lld expert_cache_mib=%lld "
    "expert_slots_primary=%lld expert_cache_primary_mib=%lld spec=%d "
    "mtp_max=%d lookup=%d vram_free_mib=%lld cvec=%s arena_mib=%lld pool_workers=%d pcie_frac=%.2f "
    "spec_min_p=%.2f conversation_cache_mib=%lld conversation_cache_slots=%d "
    "conversation_cache_min_free_mib=%lld conversation_cache_min_tokens=%lld "
    "tail_role_token=%lld vram_elastic=%d "
    "prefill_cap=%lld prefill_stages=%d stream_all_min=%lld prefill_pipe=%g%s engine={version}\n"
)

COMPONENT_REVIEW_SINCE = (0, 2, 22)
_SYMBOL_FLAGS_ONLY = frozenset({"engine/cmake/strata_symbols.cmake"})
_UNPUBLISHED_BUILD_NOTE = (
    "The build commit did not resolve in the public upstream review, so the source review is not a source-to-binary "
    "attestation; native startup observations remain required."
)
COMPONENT_ENGINE_SOURCE_REVIEWS = {
    # The shipped 0.1.69 build predates the tag. Its only engine/ delta is the Windows clang symbol flags.
    "0.2.22": {"kind": "diff", "allowed": _SYMBOL_FLAGS_ONLY},
    "0.2.23": {
        "kind": "unpublished",
        "build_commit": "ebda56cbaa19",
        "build_id": "ebda56cbaa19+cuda13.0",
        "archive": "strata-engine-0.1.70-windows-x86_64-cuda-cuda13.tar.gz",
        "archive_sha256": "b8a45d1c495af4ff37fe7a1db530646214ffee80a99145aefd856f2d9cfd6757",
        "manifest_sha256": "2354706e2df7fffc7a24293971d54da9fd8dac8871bd13e527db4de5d30e22a4",
        "member": "strata.exe",
        "present": {
            _COMPONENT_ENGINE_INFO.format(version="0.1.70"): 1,
            "STRATA_PF_SYNC_DEBUG": 2,
            "--conversation-cache-mib": 9,
            "--conversation-cache-min-tokens": 2,
            "strata serve: DFlash2 drafter on (": 1,
            "STRATA_BATCH_DF2: ": 4,
            "strata generate: layer split: CUDA": 11,
            "strata generate: elastic K/V: ": 1,
            "strata generate: 0-slot expert cache mode (k_floor = 0):": 1,
        },
        "absent": ("engine=0.1.69",),
        "diff_allowed_if_resolved": frozenset(),
    },
    ("0.2.27", "strata-engine"): {
        "kind": "diff",
        "engine_version": "0.1.73",
        "release_commit": "781d7d55abe30e99eb9394a8601f68536cf99f6c",
        "build_commit": "5fc48465d8f7",
        "build_id": "5fc48465d8f7+cuda13.0",
        "allowed": frozenset({"engine/src/ling32/ling32_main.cpp"}),
        "archive": "strata-engine-0.1.73-windows-x86_64-cuda-cuda13.tar.gz",
        "archive_sha256": "565f9ef08481ea807edc19f9ea6f9b30356758089c0eb2bf6265e84c3379b186",
        "manifest_sha256": "1ad0f33dbd81979715213d12f189ea67ec01c59887d0d1e73fa2a1c8f50d7f0e",
        "member": "strata.exe",
        "present": {
            _COMPONENT_ENGINE_INFO.format(version="0.1.73"): 1,
            "STRATA_PF_SYNC_DEBUG": 2,
            "--conversation-cache-mib": 9,
            "--conversation-cache-min-tokens": 2,
            "strata serve: DFlash2 drafter on (": 1,
            "STRATA_BATCH_DF2: ": 4,
            "strata generate: layer split: CUDA": 11,
            "strata generate: elastic K/V: ": 1,
            "strata generate: 0-slot expert cache mode (k_floor = 0):": 1,
            "strata: deterministic mode ON (--deterministic / STRATA_DETERMINISTIC=1): every missed expert is computed on the GPU ": 1,
            "strata peer: STRATA_PEER_AUTONOMOUS is off: it is only enabled when the main card is sm_120 (Blackwell); ": 1,
            "hy_v4_flash": 39,
        },
        "absent": ("engine=0.1.70", "engine=0.1.74", "--draft-tap output|block-input", "STRATA_I8_PASCAL_GRID",
                   "strata hc: CUDA%d: the rdna read differs from the plain read on this card - not used: %s",
                   "--loop-adapter", "--loop-cd-think-ids"),
    },
}


def _review_component_engine_source(src, commit, build_commit, *, allowed=_SYMBOL_FLAGS_ONLY,
                                    refusal="component build and Strata tag differ in reviewed engine sources"):
    changes = git(src, "diff", "--name-only", "--no-renames", build_commit, commit, "--", "engine/").splitlines()
    if set(changes) - allowed:
        raise Incomplete(refusal)


def git_commits_for_prefix(src, prefix):
    """Find commit objects, without resolving ref names or guessing from git's ambiguous-revision diagnostics."""
    objects = git(src, "rev-parse", f"--disambiguate={prefix}").splitlines()
    return [object_id for object_id in objects if git(src, "cat-file", "-t", object_id).strip() == "commit"]


def archive_member_marker_counts(archive, member, patterns) -> dict[str, int]:
    """Count literal non-overlapping byte matches in one member of an already inspected engine archive."""
    encoded = {pattern: pattern.encode("ascii") for pattern in patterns}
    if not encoded:
        return {}
    if not all(encoded.values()):
        raise ValueError("an engine marker cannot be empty")
    counts, next_start = dict.fromkeys(encoded, 0), dict.fromkeys(encoded, 0)
    overlap = max(map(len, encoded.values())) - 1
    try:
        with tarfile.open(archive, "r|gz") as tar:
            for info in tar:
                if info.name != member:
                    continue
                if not info.isreg() or info.issparse():
                    raise Incomplete(f"engine marker scan: {member} is not a regular file")
                with tar.extractfile(info) as stream:
                    previous, consumed = b"", 0
                    for block in iter(lambda: stream.read(CHUNK), b""):
                        window = previous + block
                        base = consumed - len(previous)
                        for marker, pattern in encoded.items():
                            # Ignore hits entirely in the earlier block and preserve non-overlap across the seam.
                            start = max(next_start[marker] - base, len(previous) - len(pattern) + 1, 0)
                            while (hit := window.find(pattern, start)) >= 0:
                                counts[marker] += 1
                                start = hit + len(pattern)
                                next_start[marker] = base + start
                        previous = window[-overlap:] if overlap else b""
                        consumed += len(block)
                return counts
    except (tarfile.TarError, EOFError):
        raise Incomplete("engine marker scan: archive unreadable") from None
    raise Incomplete(f"engine marker scan: {member} is missing")


def _component_engine_review_entry(tag, reviews, component_id=QWEN_FORMAT.component_id):
    if release_version(tag) < COMPONENT_REVIEW_SINCE:
        return None
    key = tag.removeprefix("v")
    review = reviews.get((key, component_id))
    if review is None and component_id == QWEN_FORMAT.component_id:
        review = reviews.get(key)
    if review is None:
        raise Incomplete(f"no reviewed component engine source review for v{key}")
    return review


def _unpublished_build_status(src, tag, tag_commit, review):
    commits = git_commits_for_prefix(src, review["build_commit"])
    if not commits:
        return "unpublished-build-reviewed", _UNPUBLISHED_BUILD_NOTE
    if len(commits) != 1:
        raise Incomplete("component build commit prefix is ambiguous in the local Strata clone")
    _review_component_engine_source(
        src, tag_commit, commits[0], allowed=review["diff_allowed_if_resolved"],
        refusal=f"component build commit now resolves and engine/ differs from v{tag.removeprefix('v')}; review required",
    )
    return "source-diff-reviewed (build commit resolved)", "The build commit now resolves; update UPSTREAM.md."


def _component_engine_status(src, tag, tag_commit, component_id, review):
    if review["kind"] == "unpublished":
        return _unpublished_build_status(src, tag, tag_commit, review)
    engine_tag = strata_profile.engine_release_tag(tag, component_id)
    release_commit = git(src, "rev-parse", f"refs/tags/{engine_tag}^{{commit}}").strip()
    if release_commit != review["release_commit"]:
        raise Incomplete("local mapped engine tag differs from the reviewed stock release")
    _review_component_engine_source(src, release_commit, review["build_commit"], allowed=review["allowed"])
    return ("source-diff-reviewed",
            f"Build and {engine_tag} differ only in the reviewed engine files; native startup observations remain required.")


def review_component_engine(src, tag, tag_commit, component, archive_path, *,
                            reviews=COMPONENT_ENGINE_SOURCE_REVIEWS, marker_counts=None,
                            component_id=QWEN_FORMAT.component_id) -> dict:
    """Check the inspected component against the exact release review; optionally share the draft's marker scan."""
    review = _component_engine_review_entry(tag, reviews, component_id)
    if review is None:
        return {"status": "not-reviewed-before-0.2.22"}
    pin = component["pin"]
    if "archive" not in review:
        _review_component_engine_source(src, tag_commit, pin["build_commit"], allowed=review["allowed"])
        return {"status": "source-diff-reviewed"}
    build_label = "unpublished build" if review["kind"] == "unpublished" else "published build"
    if (pin["build_commit"], pin["build_id"]) != (review["build_commit"], review["build_id"]):
        raise Incomplete(f"component build is not the reviewed {build_label}")
    status, note = _component_engine_status(src, tag, tag_commit, component_id, review)
    if sha256_file(archive_path) != review["archive_sha256"]:
        raise Incomplete(f"component archive SHA-256 differs from the reviewed {build_label}")
    if pin["manifest_sha256"] != review["manifest_sha256"]:
        raise Incomplete(f"component manifest SHA-256 differs from the reviewed {build_label}")
    expected = review["present"] | dict.fromkeys(review["absent"], 0)
    extra = () if marker_counts is None else tuple(m.decode("ascii") for m in _DFLASH2_ARCHIVE_MARKERS)
    found = archive_member_marker_counts(archive_path, review["member"], (*expected, *extra))
    for marker, count in expected.items():
        if found[marker] != count:
            raise Incomplete(f"reviewed {review['member']} marker missing or changed: {marker.rstrip()}")
    if marker_counts is not None:
        marker_counts.update(found)
    return {"status": status, "build_commit": pin["build_commit"], "archive_sha256": review["archive_sha256"],
            "manifest_sha256": pin["manifest_sha256"], "markers_checked": len(expected), "note": note}


def _component_engine_checklist(src, tag, tag_commit=None, *, assets=(), selected=None, component_id=QWEN_FORMAT.component_id):
    review = _component_engine_review_entry(tag, COMPONENT_ENGINE_SOURCE_REVIEWS, component_id)
    # Historical report bytes did not include the v0.2.22 source diff (the draft still checks it).
    if review is None or "archive" not in review:
        return None
    build_label = "unpublished build" if review["kind"] == "unpublished" else "published build"
    if selected is not None:
        if selected["name"] != review["archive"]:
            raise Incomplete(f"selected component archive is not the reviewed {build_label} archive")
        assets = (selected,)
    commit = (tag_commit or git(src, "rev-parse", f"{tag}^{{commit}}").strip()
              if review["kind"] == "unpublished" else tag_commit)
    status, note = _component_engine_status(src, tag, commit, component_id, review)
    for asset in assets:
        if asset["name"] == review["archive"]:
            digest = asset.get("sha256", asset.get("digest"))
            if digest is not None and digest.removeprefix("sha256:") != review["archive_sha256"]:
                raise Incomplete(f"component release asset SHA-256 differs from the reviewed {build_label}")
    prefix = f"component engine v{tag.removeprefix('v')}: "
    build = review["build_commit"]
    if status == "unpublished-build-reviewed":
        count = len(review["present"]) + len(review["absent"])
        summary = (f"{prefix}unpublished build {build}, reviewed (archive, manifest, {count} markers); "
                   "not a source-to-binary attestation")
    elif review["kind"] == "unpublished":
        summary = f"{prefix}build {build} now resolves; source diff reviewed; update UPSTREAM.md"
    else:
        summary = f"{prefix}published build {build}, source diff reviewed; archive markers not checked"
    return {"status": status, "build_commit": build, "archive_checked": False, "summary": summary, "note": note}


def _check_coder_shard_one(source, files):
    # hf_files returns the stock model's files in shard order, with the immutable HF revision's LFS pins.
    table = literal_constants(source, ("CODER_FILES",))["CODER_FILES"]
    if not files or not isinstance(table, dict):
        raise Incomplete("stock CODER_FILES shard 1 pin is missing")
    shard = files[0]
    if table.get(shard["path"].rsplit("/", 1)[-1]) != (shard["bytes"], shard["sha256"]):
        raise Incomplete("stock CODER_FILES shard 1 size/SHA-256 differs from pinned Hugging Face LFS metadata")
    shard["sha256_source"] = "Stock setup.py CODER_FILES, cross-checked against " + shard["sha256_source"]


def draft(api, root, predecessor, *, strata_tag, omp_tag, profile_id, strata_src,
          family=None, model=None, low_ram=None, context=None, ram=None, vram=None, cpu_cores=None,
          calibration=None, calibration_host=None, calibration_date=None, parallel=None, stock_tips=False,
          gpu_inventory=None, gpus=None, gpu_roles=None, layer_split=None, pipeline_windows=None, ple_io=None, python_lock=None,
          batch_mtp=None, trim_stage_weights=None, engine_env=None, kv_streaming=None, kv_grow=None, drafting=None,
          dflash2_pack=None, draft_conf=None, drop_engine_env=None, undeclared_tool_calls=None,
          comparison_only=False, allow_prerelease=False, check=False,
          platform="windows-x86_64", backend="cuda", variant=None, engine_archive=None, downloads=None):
    if check:
        if downloads is not None:
            raise Incomplete("download inventory requires byte verification; --check uses the owner API mode only")
        if not strata_tag:
            raise Incomplete("--release or --strata-tag is required")
        snapshot, engine_snapshot, selected = _strata_release_assets(
            api, strata_tag, platform=platform, backend=backend, variant=variant, allow_prerelease=allow_prerelease)
        _check_frozen_strata_releases(root, snapshot, engine_snapshot)
        supported = selected["layout"] == "single-zip" or (
            not snapshot["prerelease"] and not prerelease_tag(strata_tag) and variant == "cuda13")
        return {"check": True, "source_release": snapshot, "assets": selected,
                **({"engine_source_release": engine_snapshot} if engine_snapshot is not snapshot else {}),
                "install_supported": supported,
                "install_note": ("Legacy profile planning still checks source and dependency compatibility."
                                 if selected["layout"] == "single-zip" else
                                 "Stable cuda13 component drafting requires --engine-archive; archive, source and "
                                 "dependency review still applies." if supported else
                                 "Component drafting is supported only for stable cuda13 releases; beta and cuda12 refused.")}
    if not all((predecessor, strata_tag, omp_tag, profile_id, strata_src)):
        raise Incomplete("--from, --release/--strata-tag, --omp-tag, --id and --strata-src are required without --check")
    since_0222 = (release_version(strata_tag) or ()) >= (0, 2, 22)
    if not PROFILE_ID.fullmatch(profile_id):
        raise Incomplete("invalid profile id")
    profile_path, release_dir = root / "profiles" / f"{profile_id}.json", root / "releases" / profile_id
    original = load(predecessor) if downloads is not None else None
    if downloads is not None:
        if omp_tag != original.data["omp"]["tag"]:
            raise Incomplete("download mode requires unchanged predecessor OMP; new OMP digests are unavailable")
        omp_identity = downloads.resolve_tag(REPOS["omp"], omp_tag)
        if omp_identity[0] != original.data["omp"]["source_commit"]:
            raise Incomplete("OMP git tag differs from the predecessor's immutable source pin")
    snapshot, engine_snapshot, selected = _strata_release_assets(
        api, strata_tag, platform=platform, backend=backend, variant=variant,
        allow_prerelease=allow_prerelease, downloads=downloads)
    _check_frozen_strata_releases(root, snapshot, engine_snapshot)
    component = None
    engine = artifact_pin(engine_snapshot, selected["engine"])
    if downloads is not None:
        engine_archive = downloads.archive_path
    if selected["layout"] == "components":
        if snapshot["prerelease"] or prerelease_tag(strata_tag):
            raise Incomplete("beta component drafting is refused even with --allow-prerelease; use --check")
        if variant != "cuda13" or engine_archive is None:
            raise Incomplete("stable component drafting requires --variant cuda13 and --engine-archive PATH")
        component = inspect_archive(Path(engine_archive), engine)
        if component["engine_version"] != selected["component_version"]:
            raise Incomplete("component manifest version differs from the selected asset")
    elif engine_archive is not None:
        raise Incomplete("--engine-archive is only for component releases")
    original = original or load(predecessor)
    data = copy.deepcopy(original.data)
    multi_input = gpu_inventory is not None or gpus is not None or gpu_roles is not None
    if multi_input and (gpu_inventory is None or (gpus is None) == (gpu_roles is None) or vram is not None):
        raise Incomplete("--gpu-inventory needs exactly one of --gpus or --gpu-roles, without scalar --vram-gib")
    if original.multi_gpu and not multi_input:
        raise Incomplete("a multi-GPU predecessor requires fresh --gpu-inventory and --gpus or --gpu-roles inputs")
    if layer_split is not None and not multi_input:
        raise Incomplete("--layer-split requires a multi-GPU plan")
    if isinstance(gpu_inventory, (str, Path)):
        gpu_inventory = inventory_cards(json.loads(Path(gpu_inventory).read_text(encoding="utf-8")))
    elif isinstance(gpu_inventory, dict):
        gpu_inventory = inventory_cards(gpu_inventory)
    measured = None
    if calibration is not None:
        # Stock tools/calibrate.py's printed result for the install of exactly this predecessor profile.
        measured = json.loads(Path(calibration).read_text(encoding="utf-8"))
        if not isinstance(measured, dict) or set(measured) != {"settings", "report"}:
            raise Incomplete("calibration input is not stock calibrate.py's printed result")
        if not measured["settings"]:
            raise Incomplete("stock calibration kept every default: the predecessor already is the calibrated profile")
        if "calibration" in data["strata"] or (strata_tag, omp_tag) != (data["strata"]["tag"], data["omp"]["tag"]):
            raise Incomplete("a calibration applies only to the uncalibrated profile and tuple it was measured on")
    if data["host"]["os"] != "windows":
        raise Incomplete("only the reviewed native Windows planning lane is supported")
    strata_commit, strata_tag_object = snapshot["peeled_commit"], snapshot["tag_object_sha"]
    omp_commit, omp_tag_object = omp_identity if downloads is not None else api.commit(REPOS["omp"], omp_tag)
    if git(strata_src, "rev-parse", f"{strata_tag}^{{commit}}").strip() != strata_commit:
        raise Incomplete("local candidate tag differs from live GitHub commit")
    component_review = None
    marker_counts = {} if (drafting or data["strata"].get("drafting")) == "dflash2" else None
    if component is not None:
        component_review = review_component_engine(strata_src, strata_tag, strata_commit, component,
                                                   Path(engine_archive), marker_counts=marker_counts)
        if "archive_sha256" not in component_review:
            component_review = None  # Preserve the historical report and draft artifacts.
    old = data["strata"]["commit"]
    old_tag = data["strata"]["tag"]
    def candidate_file(path, *, binary=False):
        return stock_file(strata_src, strata_commit, strata_tag, path, binary=binary)
    source = candidate_file("setup.py")
    if component:
        user_args_pins = ({USER_ARGS_0_2_27} if strata_tag.removeprefix("v") == "0.2.27" else
                          {USER_ARGS_0_2_1, USER_ARGS_0_2_2})
        if reviewed_hash(ast.parse(candidate_file("strata_control/user_args.py"))) not in user_args_pins:
            raise Incomplete("stock user-args stamping changed; review required")
    if measured is not None:
        stock = literal_constants(candidate_file("tools/calibrate.py"), ("DEFAULTS",))
        older_defaults = {k: v for k, v in CALIBRATION_DEFAULTS.items() if not k.startswith("--adapt-")}
        if stock["DEFAULTS"] not in (older_defaults, CALIBRATION_DEFAULTS):
            raise Incomplete("stock calibration DEFAULTS changed; review required")
        if set(measured["settings"]) - set(stock["DEFAULTS"]):
            raise Incomplete("calibration settings are not supported by this stock release")
    old_source = stock_file(strata_src, old, old_tag, "setup.py")
    dependency_constants = [k for k in CONSTANTS if k != "LLAMA_CPP_COMMIT" or not has_terminal_layout(strata_tag)]
    constants, prior = literal_constants(source, dependency_constants), literal_constants(old_source, dependency_constants)
    lock = data["strata"]["python_lock"]
    if sha256_bytes((root / lock["path"]).read_bytes()) != lock["sha256"]:
        raise Incomplete("predecessor Python lock is missing or changed")
    new_lock = None
    if python_lock is not None:
        relative = Path(python_lock)
        if (relative.is_absolute() or relative.parts[:1] != ("locks",) or ".." in relative.parts
                or not (root / relative).is_file()):
            raise Incomplete("--python-lock must name a repository file under locks/")
        lock_bytes = (root / relative).read_bytes()
        new_lock = (relative.as_posix(), lock_bytes.decode("utf-8"), lock["python"])
    dependencies = dependency_review(strata_src, old, strata_commit, constants, prior, new_lock=new_lock,
                                     source=source, prior_source=old_source, old_tag=old_tag, candidate_tag=strata_tag)
    if new_lock is not None:
        data["strata"]["python_lock"] = {"path": new_lock[0], "python": lock["python"],
                                         "sha256": sha256_bytes(lock_bytes)}
    if has_terminal_layout(strata_tag):
        # Stock get_llama_cpp() now returns only a local override or None, not an archive download.
        data["strata"]["artifacts"].pop("llama_cpp_archive", None)
    elif constants["LLAMA_CPP_COMMIT"] not in data["strata"]["artifacts"].get("llama_cpp_archive", {}).get("url", ""):
        raise Incomplete("predecessor llama.cpp archive does not pin stock setup's commit")
    setup = data["strata"]["setup_args"]
    layer_split = setup.get("layer_split", "auto") if layer_split is None else layer_split
    # A host fact like the GPU model: given here, else kept from the predecessor; None for cores all alike.
    cores = tuple(cpu_cores) if cpu_cores is not None else tuple(data["host"].get("cpu_cores") or ()) or None
    if cores is not None and measured is not None:
        raise Incomplete("a calibration on a hybrid CPU is unreviewed: stock setup and calibrate both set --pool-workers")
    # Stock setup's opt-ins carry forward like the GPU: batch slots (`--parallel N`; 1 = one at a time) and the engine
    # flags its printed host recommendations name. Both are planned again from this release's setup.
    parallel = setup.get("parallel") if parallel is None else (parallel if parallel >= 2 else None)
    pinned_tips = data["strata"].get("stock_tips") or {}
    want_tips = stock_tips or bool(pinned_tips)
    pinned_pipeline = data["strata"].get("pipeline_windows")
    if pipeline_windows == "stock":
        if pinned_pipeline is None:
            raise Incomplete("strata.pipeline_windows: nothing to drop")
        pipeline_windows = None
    else:
        pipeline_windows = pinned_pipeline if pipeline_windows is None else pipeline_windows
    if pipeline_windows is not None:
        if type(pipeline_windows) is not int or pipeline_windows != 2:
            raise Incomplete("strata.pipeline_windows: exactly the integer 2 required")
        if not multi_input:
            raise Incomplete("strata.pipeline_windows: requires a multi-card layer-split plan")
        if parallel is not None and parallel >= 2:
            raise Incomplete("strata.pipeline_windows: incompatible with --parallel >= 2 (batch slots)")
    pinned_ple_io = data["strata"].get("ple_io")
    if ple_io == "stock":
        if pinned_ple_io is None:
            raise Incomplete("strata.ple_io: nothing to drop")
        ple_io = None
    else:
        ple_io = pinned_ple_io if ple_io is None else ple_io
    if ple_io is not None:
        if ple_io != "direct":
            raise Incomplete("strata.ple_io: exactly 'direct' required")
        version = release_version(component["engine_version"] if component else strata_tag.removeprefix("v"))
        if version is None or version < PLE_RESIDENCY_SINCE:
            raise Incomplete("strata.ple_io: requires engine 0.1.52 or newer "
                             "(the automatic RAM PLE residency it replaces)")
    pinned_batch_mtp = data["strata"].get("batch_mtp")
    if batch_mtp == "stock":
        if pinned_batch_mtp is None:
            raise Incomplete("strata.batch_mtp: nothing to drop")
        batch_mtp = None
    else:
        batch_mtp = pinned_batch_mtp if batch_mtp is None else batch_mtp
    if batch_mtp is not None:
        if batch_mtp is not True:
            raise Incomplete("strata.batch_mtp: exactly true required")
        if multi_input:
            raise Incomplete("strata.batch_mtp: requires a single-card plan")
        if type(parallel) is not int or parallel < 2:
            raise Incomplete("strata.batch_mtp: requires --parallel >= 2 (batch slots)")
        version = release_version(component["engine_version"] if component else strata_tag.removeprefix("v"))
        if version is None or version < BATCH_MTP_SINCE:
            raise Incomplete("strata.batch_mtp: requires engine 0.1.54 or newer")
    pinned_trim = data["strata"].get("trim_stage_weights")
    trim_stage_weights = pinned_trim if trim_stage_weights is None else trim_stage_weights
    if trim_stage_weights is not None:
        if trim_stage_weights is not True:
            raise Incomplete("strata.trim_stage_weights: exactly true required")
        if not multi_input:
            raise Incomplete("strata.trim_stage_weights: requires a multi-card layer-split plan")
        if not isinstance(layer_split, str) or not re.fullmatch(r"[1-9][0-9]?", layer_split):
            raise Incomplete("strata.trim_stage_weights: requires a manual --layer-split point, not auto")
    carried_groups = (engine_env_groups(data["strata"]["engine_env"], data["strata"]["engine_version"])
                      if "engine_env" in data["strata"] else frozenset())
    if carried_groups is None:
        raise Incomplete("strata.engine_env: carried environment is not a union of complete reviewed stock groups")
    requested_groups = set(engine_env or ())
    dropped_groups = set(drop_engine_env or ())
    if (requested_groups | dropped_groups) - ENGINE_ENV_GROUPS.keys():
        raise Incomplete("strata.engine_env: unknown stock environment group")
    if dropped_groups - carried_groups or dropped_groups & requested_groups:
        raise Incomplete("strata.engine_env: drop only carried groups, without also requesting them")
    groups = (carried_groups - dropped_groups) | requested_groups
    engine_version = component["engine_version"] if component else strata_tag.removeprefix("v")
    candidate_tables = engine_env_group_values(engine_version)
    version = release_version(engine_version)
    pinned_drafting = data["strata"].get("drafting")
    if drafting == "stock":
        if pinned_drafting is None:
            raise Incomplete("strata.drafting: nothing to drop")
        drafting = None
    else:
        drafting = pinned_drafting if drafting is None else drafting
    if draft_conf is not None and (pinned_drafting != "dflash2" or drafting != "dflash2"):
        raise Incomplete("strata.drafting_args: --draft-conf requires strata.drafting dflash2 on the base profile")
    drafting_args = ({"--draft-conf": draft_conf} if draft_conf is not None
                     else data["strata"].get("drafting_args")) if drafting is not None else None
    pinned_tuned = dflash2.is_tuned(original.data["model"].get("dflash2_source"))
    if dflash2_pack == "stock":
        if not pinned_tuned:
            raise Incomplete("--dflash2-pack: nothing to drop")
        tuned = False
    else:
        tuned = pinned_tuned or dflash2_pack == "tuned"
    conflict = drafting_conflicts(drafting=drafting, version=version, component=component is not None,
                                  multi_input=multi_input, parallel=parallel, pipeline_windows=pipeline_windows,
                                  batch_mtp=batch_mtp, calibration=calibration is not None or "calibration" in data["strata"],
                                  tuned=tuned)
    if conflict is not None:
        raise Incomplete(conflict)
    if groups:
        if engine_version not in ENGINE_ENV_REVIEWED_ENGINES:
            raise Incomplete("strata.engine_env: engine version outside the exact reviewed set")
        if groups - candidate_tables.keys():
            raise Incomplete("strata.engine_env: group not reviewed for this engine: "
                             + ", ".join(sorted(groups - candidate_tables.keys())))
        if "parallel_stack" in groups and (type(parallel) is not int or parallel < 2):
            raise Incomplete("strata.engine_env: parallel_stack requires --parallel >= 2")
    if kv_streaming not in (None, "off"):
        raise Incomplete("kv_streaming: only off is an explicit draft pin")
    kv_streaming = setup.get("kv_streaming", "auto") if kv_streaming is None else kv_streaming
    new_kv_off = kv_streaming == "off" and setup.get("kv_streaming") != "off"
    if kv_streaming == "off" and (multi_input or version is None or version < KV_STREAMING_OFF_SINCE):
        raise Incomplete("kv_streaming off requires a single-card plan and engine 0.1.55 or newer")
    pinned_kv_grow = data["strata"].get("kv_grow")
    kv_grow = pinned_kv_grow if kv_grow is None else kv_grow
    if kv_grow is not None:
        if kv_grow is not True:
            raise Incomplete("strata.kv_grow: exactly true required")
        if multi_input or kv_streaming != "off":
            raise Incomplete("strata.kv_grow: requires a single-card plan with --kv-streaming off")
        if version is None or version < KV_GROW_SINCE:
            raise Incomplete("strata.kv_grow: requires engine 0.1.55 or newer")
    planning = dict(family=family or setup["family"], model=model or setup["model"],
                      context=context or setup["context"], ram=ram if ram is not None else data["host"]["min_total_ram_gib"],
                      vram=None if multi_input else vram if vram is not None else data["host"]["min_gpu_vram_mib"] / 1024,
                      kv=setup["kv"], gpu=None if multi_input else setup["gpu"],
                      gpu_inventory=gpu_inventory, gpus=gpus, gpu_roles=gpu_roles, layer_split=layer_split or "auto",
                      port=data["server"]["port"], cpu_cores=cores,
                      parallel=parallel, tips=pinned_tips or want_tips,
                      gpu_arch=None if multi_input else GPU_MODEL_ARCH.get(data["host"]["gpu_model"]),
                      engine_version=tuple(int(n) for n in component["engine_version"].split(".")) if component else None,
                      strata_tag=strata_tag, setup_config_source=(candidate_file("strata_control/setup_config.py")
                                                                  if release_version(strata_tag) >= (0, 2, 13) else None),
                      low_ram=setup["low_ram"] if low_ram is None else low_ram)
    auto_plan = None
    if kv_streaming == "off":
        plan, auto_plan = kv_streaming_plans(source, **planning)
    else:
        plan = stock_plan(source, **planning)
    stock_setup_plan = copy.deepcopy(plan)
    if drafting is not None and (plan["setup_args"]["family"] not in ("qwen", "unsloth") or plan.get("model_format") is not None):
        raise Incomplete("strata.drafting: only the qwen and unsloth GGUF families are reviewed")
    sm86 = {}
    if groups:
        archs = {card["arch"] for card in plan["host"].get("gpus", [])}
        if "sm86_table" in groups and (not multi_input or "86" not in archs or len(archs) < 2):
            raise Incomplete("strata.engine_env: sm86_table requires a mixed-architecture multi-GPU plan including sm_86")
        if since_0222 and "sm86_table" in groups:
            sm86["sm86_vram_mib"] = min(card["min_gpu_vram_mib"] for card in plan["host"]["gpus"])
        if "qsa_split_attn" in groups and (component is None or component["pin"].get("backend") != "cuda"):
            raise Incomplete("strata.engine_env: qsa_split_attn requires a CUDA engine component")
        if "env" in plan["config_keys"] and "setup_env" not in plan:
            raise Incomplete("strata.engine_env: stock writes config env without a reviewed setup_env pin")
        planned_engine_env = dict(sorted((k, v) for group in groups for k, v in candidate_tables[group].items()))
        try:
            env = engine_env_union({"setup_env": plan.get("setup_env", {}), "engine_env": planned_engine_env})
        except ValueError as exc:
            raise Incomplete(f"strata.engine_env: {exc}") from None
        problems = engine_env_preconditions(
            groups, engine_version=engine_version, multi_gpu=multi_input,
            archs=tuple(card["arch"] for card in plan["host"]["gpus"]) if multi_input else
                  tuple(arch for arch in (planning["gpu_arch"],) if arch),
            family=plan["setup_args"]["family"], model=plan["setup_args"]["model"], env=env,
            kv=plan["setup_args"]["kv"], parallel=parallel, drafting=drafting)
        if problems:
            raise Incomplete(problems[0])
    server_key = source_server_review(strata_src, strata_commit, engine_version, groups, strata_tag=strata_tag, **sm86)
    if measured is not None:
        # Bind calibration to the measured model/context/topology before composing the explicit stock opt-ins.
        # Slots are a server config key; tips are appended after calibrate.apply, as during install.
        measured_setup = {k: v for k, v in setup.items() if k != "parallel"}
        planned_setup = {k: v for k, v in plan["setup_args"].items() if k != "parallel"}
        measured_flags = tipped_flags(plan["expected_engine_flags"], pinned_tips)
        if pinned_pipeline is not None:
            measured_flags = tipped_flags(measured_flags, {"--pipeline-windows": str(pinned_pipeline)})
        if pinned_ple_io is not None:
            measured_flags = tipped_flags(measured_flags, {"--ple-io": pinned_ple_io})
        for flag, pinned in (("--batch-mtp", pinned_batch_mtp), ("--trim-stage-weights", pinned_trim),
                             ("--kv-grow", pinned_kv_grow)):
            if pinned is not None:
                measured_flags = tipped_flags(measured_flags, {flag: None})
        if (planned_setup != measured_setup
                or measured_flags != data["strata"]["expected_engine_flags"]):
            raise Incomplete("stock setup plans a different install than the measured one: recalibrate")
        if original.multi_gpu:
            identity = ("gpu_index", "gpu_model", "arch", "pci_bus_id", "display_attached")
            if ([tuple(card[k] for k in identity) for card in plan["host"]["gpus"]]
                    != [tuple(card[k] for k in identity) for card in original.gpu_requirements]):
                raise Incomplete("stock setup plans different cards than the measured install: recalibrate")
        plan["expected_engine_flags"] = calibrated_flags(plan["expected_engine_flags"], measured["settings"])
    dropped = sorted(set(pinned_tips) - set(plan["stock_tips"] or {}))
    if want_tips:
        if not pinned_tips and not plan["stock_tips"]:
            raise Incomplete("stock setup does not recommend any engine flag for this planning host")
        plan["expected_engine_flags"] = tipped_flags(plan["expected_engine_flags"], plan["stock_tips"])
        host = plan["host"]
        host["min_total_ram_gib"] = max(host["min_total_ram_gib"], plan["tips_ram"]["min_total_ram_gib"])
        host["min_available_ram_gib_at_start"] += plan["tips_ram"]["extra_available_ram_gib"]
        if auto_plan is not None:
            auto_host = auto_plan["host"]
            auto_host["min_total_ram_gib"] = max(auto_host["min_total_ram_gib"], auto_plan["tips_ram"]["min_total_ram_gib"])
            auto_host["min_available_ram_gib_at_start"] += auto_plan["tips_ram"]["extra_available_ram_gib"]
    if pipeline_windows is not None:
        plan["expected_engine_flags"] = tipped_flags(plan["expected_engine_flags"],
                                                   {"--pipeline-windows": str(pipeline_windows)})
    if ple_io is not None:
        plan["expected_engine_flags"] = tipped_flags(plan["expected_engine_flags"], {"--ple-io": ple_io})
    for flag, pinned in (("--batch-mtp", batch_mtp), ("--trim-stage-weights", trim_stage_weights), ("--kv-grow", kv_grow)):
        if pinned is not None:
            plan["expected_engine_flags"] = tipped_flags(plan["expected_engine_flags"], {flag: None})
    platforms = ("windows-x64", "darwin-arm64", "linux-x64")
    names = ["omp-" + p + (".exe" if p == "windows-x64" else "") for p in platforms]
    omp_assets = ({name: data["omp"]["artifacts"][platform] for platform, name in zip(platforms, names)}
                  if downloads is not None else api.assets(REPOS["omp"], omp_tag, names))
    check_frozen_client(root, omp_tag, omp_commit, omp_tag_object, omp_assets)
    repo, revision, files = hf_files(api, plan)
    if since_0222 and plan["setup_args"]["family"] == "coder":
        _check_coder_shard_one(source, files)
    drafter_source = (dflash2_pins(api, strata_src, strata_commit, engine_archive, engine,
                                  server_key=server_key, strata_tag=strata_tag, marker_counts=marker_counts or None)
                      if drafting is not None else None)
    if tuned:
        if drafter_source["runtime_pack"] != "selq4":
            raise Incomplete("pinned engine lacks Q4_0 selector support; the tuned pack is unusable")
        drafter_source["tuned"] = dflash2_tuned_pin(snapshot, strata_src, strata_commit, strata_tag=strata_tag)
    if plan.get("model_format") != nvfp4.FORMAT:
        mtp_source = candidate_file("tools/mtp_fetch.py")
        mtp_old = stock_file(strata_src, old, old_tag, "tools/mtp_fetch.py")
        mtp_revision, tensor_hashes = mtp_pin(mtp_source)
        old_revision, old_hashes = mtp_pin(mtp_old)
        if mtp_revision != old_revision or (old_hashes is not None and tensor_hashes != old_hashes):
            raise Incomplete("stock MTP tensors changed: predecessor tensor manifest cannot be reused")
        mtp = data["model"]["mtp_source"]
        if mtp["revision"] != mtp_revision or not SHA256.fullmatch(str(mtp.get("tensor_manifest_sha256", ""))):
            raise Incomplete("MTP tensor manifest does not match stock pinned revision")
        hf_mtp, _ = api.get(f"{HF}/api/models/{mtp['repository']}/revision/{mtp['revision']}")
        if not isinstance(hf_mtp, dict) or hf_mtp.get("sha") != mtp["revision"]:
            raise Incomplete("MTP revision cannot be resolved")
    data.update(profile_id=profile_id, status="draft")
    gpu_description = (" + ".join(card["gpu_model"] for card in plan["host"]["gpus"]) if multi_input
                       else data["host"]["gpu_model"])
    data["description"] = (f"Stock Strata {strata_tag} with stock OMP {omp_tag.removeprefix('v')}; "
                           f"{plan['model_name']} on {gpu_description}, native Windows, text only, "
                           f"{plan['setup_args']['context']:,}-token context. Stock setup-derived thresholds and "
                           "flags; no hardware qualification or inherited receipts.")
    if comparison_only:
        data["description"] = "Comparison-only quality-first candidate. " + data["description"]
    if measured is not None:
        data["description"] += (" Stock calibration pinned: " + " ".join(f"{k} {v}" for k, v in measured["settings"].items())
                                + f" (tools/calibrate.py on {calibration_host}).")
    if parallel or plan["stock_tips"]:
        chosen = ([f"--parallel {parallel}"] if parallel else []) + [f"{k} {v}" for k, v in (plan["stock_tips"] or {}).items()]
        data["description"] += " Stock setup recommendations pinned: " + ", ".join(chosen) + "."
    if "--prefill" in dropped and version is not None and version >= (0, 1, 57):
        data["description"] += (f" Stock {strata_tag} no longer prints the prefill tip for this card; bare "
                                f"--prefill auto takes engine {engine_version}'s 32768-token NVIDIA ceiling.")
    if pipeline_windows is not None:
        data["description"] += f" Stock pipeline windows pinned: --pipeline-windows {pipeline_windows}."
    if ple_io is not None:
        data["description"] += (" Stock PLE direct reads pinned: --ple-io direct "
                                "(the PLE table stays on direct SSD reads instead of the engine's automatic RAM residency).")
    if batch_mtp is not None:
        data["description"] += (" Stock per-slot MTP pinned: --batch-mtp "
                                "(each batch slot verifies one MTP proposal per window; stock's app turns it on "
                                "for one card of 24 GB or more with 2+ slots).")
    if trim_stage_weights is not None:
        data["description"] += (" Stock stage weight trim pinned: --trim-stage-weights "
                                "(each card loads only its own layers' dense weights; needs the manual split point).")
    if groups:
        data["description"] += (" Stock engine environment pinned: " + ", ".join(sorted(groups))
                                + " (config env, stock values).")
    if kv_streaming == "off":
        data["description"] += (" Stock KV streaming off pinned: --kv-streaming off "
                                "(KV stays in VRAM; no --kv-resident; batch row kernels stay on).")
    if kv_grow is not None:
        data["description"] += (" Stock KV growth pinned: --kv-grow "
                                "(KV takes VRAM only for reached cells; one GPU).")
    if drafter_source is not None:
        data["description"] += (" Stock DFlash2 alone pinned: drafting=dflash2, packed offline from immutable inputs"
                                + (f" with {parallel} batch slots, one drafter per slot "
                                   f"(engine {engine_version} STRATA_BATCH_DF2)" if parallel is not None else "")
                                + "; no pipeline windows and no silent MTP fallback.")
        if tuned:
            data["description"] += (
                f" Stock tuned DFlash2 pack pinned: {dflash2.TUNED_NAME} from the {dflash2.TUNED_REPOSITORY} "
                f"{strata_tag} release (Apache-2.0, modified by Strata); stock prefers it on one resident card "
                + ("at the card-specific --draft-conf (0.55 on big-Blackwell IQ3_S, otherwise 0.35)"
                   if version is not None and version >= (0, 1, 59) else "at --draft-conf 0.35")
                + "; the standard packs stay as stock's fallback, which start verification refuses.")
        if drafting_args is not None:
            data["description"] += (
                f" Stock DFlash2 confidence pinned: --draft-conf {drafting_args['--draft-conf']} through user_args; "
                "every other drafter flag stays stock's.")
    defaults = engine_defaults_note(component["engine_version"] if component else None,
                                    multi_gpu=multi_input, ple_io=ple_io, parallel=parallel,
                                    pipeline_windows=pipeline_windows, engine_env_groups=groups,
                                    drafting_reason=None if drafting is not None else
                                                    ("batch slots" if parallel is not None and parallel > 1
                                                     else "--pipeline-windows" if pipeline_windows is not None
                                                     else "Coder is not a DFlash2 model"
                                                     if plan["setup_args"]["family"] == "coder" else None))
    if defaults is not None:
        data["description"] += " " + defaults
        plan["notes"].append(defaults)
    if release_version(omp_tag) >= (18, 13, 2):
        edit = f"Stock OMP {omp_tag.removeprefix('v')} selects replace editing for Qwen3.8; no edit-mode override is pinned."
        data["description"] += " " + edit
        plan["notes"].append(edit)
    if gpu_roles:
        roles = plan["setup_args"]["gpu_roles"]
        data["description"] += (" Stock GPU roles pinned: --gpu-roles "
                                + ",".join(f"{i}={role}" for i, role in roles.items())
                                + f" (Main GPU {next(i for i, role in roles.items() if role == 'main')} last).")
    if (layer_split or "auto") != "auto":
        data["description"] += f" Stock manual layer split pinned: --layer-split {layer_split}."
    if cores is not None:
        data["host"]["cpu_cores"] = list(cores)
        workers = flag_pairs(plan["expected_engine_flags"]).get("--pool-workers")
        data["description"] += (f" Hybrid CPU, {cores[0]} performance + {cores[1]} efficiency cores"
                                + (f": stock --pool-workers {workers}." if workers else
                                   ": no stock --pool-workers (not more efficiency than performance cores)."))
    else:
        data["host"].pop("cpu_cores", None)
    # Round model download estimates upward using the exact freshly resolved sizes.
    disk = plan["thresholds"]["fresh_disk_gb"] + max(0, sum(f["bytes"] for f in files) / 1e9
                                                        - literal_constants(source, ("MODELS",))["MODELS"][plan["setup_args"]["model"]]["download_gb"])
    setup_floors = {**{key: value for key, value in plan["host"].items() if key != "gpus"},
                    "min_free_disk_gib": math.ceil(disk * 1e9 / 2**30)}
    drafter_gib = 0
    if drafter_source is not None:
        vocab_bytes = len(candidate_file("data/draft_vocab.bin", binary=True))
        tuned_bytes = 0
        if tuned:
            tuned_bytes = 2 * dflash2.TUNED_BYTES + sum(
                len(candidate_file(f"{dflash2.TUNED_LICENSE_FOLDER}/{src}", binary=True))
                for src in dflash2.TUNED_LICENSE)
        drafter_gib = math.ceil((sum(entry["bytes"] for entry in drafter_source["files"])
                                + sum(pack["bytes"] for pack in drafter_source["packs"].values())
                                + vocab_bytes + tuned_bytes) / 2**30)
        setup_floors["min_free_disk_gib"] += drafter_gib
    # Setup estimates omit observed peaks. Only a newly pinned KV-off plan may replace a
    # setup-derived streamed-KV RAM floor; operationally raised floors always carry forward.
    host_floors = {key: {"predecessor": data["host"][key], "setup": value,
                         "selected": max(data["host"][key], value)} for key, value in setup_floors.items()}
    if drafter_source is not None:
        host_floors["min_free_disk_gib"]["dflash2_extra_gib"] = drafter_gib
    if new_kv_off:
        for key in ("min_total_ram_gib", "min_available_ram_gib_at_start"):
            values = host_floors[key]
            values["streamed_setup"] = auto_plan["host"][key]
            if values["predecessor"] <= values["streamed_setup"]:
                values["selected"] = values["setup"]
                values["derivation"] = ("kv_streaming off: stock's non-streaming floor replaces the streamed-KV "
                                         "floor the predecessor took from setup")
            else:
                values["derivation"] = ("kv_streaming off: operationally raised predecessor floor retained. "
                                         "Selected=max(predecessor, setup).")
    if plan["budget_plan"]:
        derivations = {
            "min_total_ram_gib": "ceil(budget + UNSLOTH_RAM_LEFT_GB + ceil(kv_ram_gb)); also at least the "
                                 "stock KV-streaming threshold. This floor preserves setup's planned budget.",
            "min_available_ram_gib_at_start": "ceil(budget + kv_ram_gb + UNSLOTH_RAM_LEFT_GB): the stock "
                                              "reserve covers the OS, engine and file cache beside experts and KV.",
            "min_free_disk_gib": "ceil((max(MODELS.download_gb, exact pinned shard bytes / 1e9) + 8) * 1e9 / "
                                 "2**30): stock fresh-install need, no low-RAM experts.bin or Q2_0 conversion.",
            "min_driver_major": "Stock setup.py MIN_DRIVER for its CUDA runtime."}
        for key, values in host_floors.items():
            values["derivation"] = derivations[key] + " Selected=max(predecessor, setup)."
    if plan["budget_plan"] or kv_streaming == "off":
        data["host_floors"] = host_floors
    else:
        data.pop("host_floors", None)
    data["host"].update({key: values["selected"] for key, values in host_floors.items()})
    if multi_input:
        # Preserve established capacity by exact model, not a potentially renumbered index.
        prior_cards = gpu_requirements(original.data["host"])
        new_cards = copy.deepcopy(plan["host"]["gpus"])
        for card in new_cards:
            card["min_gpu_vram_mib"] = max([card["min_gpu_vram_mib"]] + [old["min_gpu_vram_mib"]
                for old in prior_cards if old["gpu_model"] == card["gpu_model"]])
        for key in ("gpu_index", "gpu_model", "min_gpu_vram_mib", "display_attached"):
            data["host"].pop(key, None)
        data["host"]["gpus"] = new_cards
    strata = data["strata"]
    if undeclared_tool_calls is not None:
        strata["undeclared_tool_calls"] = undeclared_tool_calls
    strata.update(tag=strata_tag, commit=strata_commit,
                  engine_version=component["engine_version"] if component else strata_tag.removeprefix("v"),
                  setup_args=plan["setup_args"], expected_engine_flags=plan["expected_engine_flags"], model_name=plan["model_name"])
    if component:
        strata["engine_component"] = component["pin"]
    else:
        strata.pop("engine_component", None)
    if plan["budget_plan"]:
        strata["budget_plan"] = plan["budget_plan"]
    else:
        strata.pop("budget_plan", None)
    if "setup_env" in plan:
        strata["setup_env"] = plan["setup_env"]
    else:
        strata.pop("setup_env", None)
    if measured is not None:
        strata["calibration"] = {"settings": measured["settings"], "measured_on": calibration_host,
                                 "date": calibration_date, "source_profile": original.id,
                                 "source_fingerprint": original.fingerprint, "report": measured["report"]}
    if plan["stock_tips"]:
        strata["stock_tips"] = plan["stock_tips"]
    else:
        strata.pop("stock_tips", None)
    if pipeline_windows is not None:
        strata["pipeline_windows"] = pipeline_windows
    else:
        strata.pop("pipeline_windows", None)
    if drafting is not None:
        strata["drafting"] = drafting
    else:
        strata.pop("drafting", None)
    if drafting_args is not None:
        strata["drafting_args"] = drafting_args
    else:
        strata.pop("drafting_args", None)
    if ple_io is not None:
        strata["ple_io"] = ple_io
    else:
        strata.pop("ple_io", None)
    if batch_mtp is not None:
        strata["batch_mtp"] = batch_mtp
    else:
        strata.pop("batch_mtp", None)
    if trim_stage_weights is not None:
        strata["trim_stage_weights"] = trim_stage_weights
    if groups:
        strata["engine_env"] = planned_engine_env
    else:
        strata.pop("engine_env", None)
    if kv_grow is not None:
        strata["kv_grow"] = kv_grow
    forbidden = set(strata["forbidden_engine_flags"]) | {"--mmap-experts", "--resident-experts", "--expert-profile-save",
                                                         "--resident-budget-gib", "--draft-vocab"}
    if version is not None and version >= START_PATH_REVIEW_SINCE:
        forbidden.update(DFLASH2_START_FLAGS)
    if kv_streaming == "off":
        forbidden.add("--kv-resident")
    strata["forbidden_engine_flags"] = sorted(forbidden - set(plan["expected_engine_flags"]))
    strata["artifacts"]["engine_archive"] = engine
    if repo != data["model"]["repository"] and plan.get("model_format") != nvfp4.FORMAT:
        # A different model repository never inherits the predecessor's license.
        card = (api.get(f"{HF}/api/models/{repo}/revision/{revision}")[0] or {}).get("cardData") or {}
        spdx = card.get("license")
        if not isinstance(spdx, str) or not spdx:
            raise Incomplete("model license unavailable at the pinned revision")
        data["model"]["license"] = spdx if spdx != "other" else f"other ({repo} license; see the repository)"
    data["model"].update(repository=repo, revision=revision, variant=plan["setup_args"]["family"],
                         quantization=plan["setup_args"]["model"], files=files)
    if drafter_source is not None:
        data["model"]["dflash2_source"] = drafter_source
    else:
        data["model"].pop("dflash2_source", None)
    if plan.get("model_format") == nvfp4.FORMAT:
        lock_path = "locks/strata-nvfp4-local-cp313-win_amd64.txt"
        strata["conversion_lock"] = {"path": lock_path, "sha256": sha256_file(root / lock_path)}
        recipe, requirements = (sha256_bytes(candidate_file(path, binary=True))
                                for path in ("tools/nvfp4_local_pack.py", "requirements-nvfp4-local.txt"))
        try:
            conversion = nvfp4.conversion_pin(recipe)
        except IntegrityError as exc:
            raise Incomplete(f"{strata_tag}: {exc}") from None
        if conversion["requirements_sha256"] != requirements:
            raise Incomplete(f"{strata_tag}: NVFP4 conversion requirements are not admitted")
        license_name = "NVIDIA Open Model Agreement + Qwen Community License 1.0"
        data["model"].update(format=nvfp4.FORMAT, conversion=conversion, license=license_name,
                             mtp_source={"repository": repo, "revision": revision, "license": license_name,
                                         "tensor_manifest_sha256": None, "kind": "checkpoint-generated"})
    else:
        data["model"].pop("format", None)
        data["model"].pop("conversion", None)
        strata.pop("conversion_lock", None)
    data["omp"].update(tag=omp_tag, version=omp_tag.removeprefix("v"), source_commit=omp_commit,
                       artifacts={p: omp_assets[n] for p, n in zip(platforms, names)},
                       context_window=plan["setup_args"]["context"])
    problems = validate(data)
    if problems:
        raise Incomplete("draft profile rejected: " + "; ".join(problems))
    profile = Profile(path=profile_path, data=data)
    ledger = json.loads((root / "docs/handoff/2026-09-30/acceptance_matrix.json").read_text())
    source_date = snapshot["published_at"] if downloads is None else snapshot["latest"]["pub_date"]
    ledger.update(prepared_date=source_date[:10], profile_id=profile.id,
                  profile_fingerprint=profile.fingerprint, execution_performed=False)
    for gate in ledger["gates"]:
        gate.update(status="not_run", receipts=[], receipt_paths=[], note=None)
    ledger_bytes = json_bytes(ledger)
    manifest = {"schema_version": 1, "candidate_id": profile.id, "status": "draft",
                "profile": {"path": f"../../profiles/{profile.id}.json", "fingerprint": profile.fingerprint},
                "qualification": {"ledger": "qualification.json", "ledger_sha256": sha256_bytes(ledger_bytes)},
                "capabilities": data["capabilities"], "claims": {"comparative_claims": False, "engine_only_comparison": False},
                "install": {"generated_files": [], "runtime_identity_sha256": None},
                "publication_authorized": False, "blockers": ["Draft: no gate has run on this tuple yet."]}
    # Compare the entire release identities, not just whether the same package can still be selected.
    if downloads is not None and engine_snapshot is not snapshot:
        fresh_app, fresh_engine, _ = _strata_release_assets(
            api, strata_tag, platform=platform, backend=backend, variant=variant,
            allow_prerelease=allow_prerelease, downloads=downloads)
        assert_same_release(snapshot, fresh_app)
        assert_same_release(engine_snapshot, fresh_engine)
    else:
        assert_same_release(snapshot, discover_release(api, REPOS["strata"], strata_tag,
                                                      allow_prerelease=allow_prerelease, downloads=downloads))
        if engine_snapshot is not snapshot:
            assert_same_release(engine_snapshot, discover_release(api, REPOS["strata"], engine_snapshot["tag"]))
    if downloads is not None and downloads.resolve_tag(REPOS["omp"], omp_tag) != omp_identity:
        raise Incomplete("OMP git tag changed during drafting")
    contents = {"qualification.json": ledger_bytes, "manifest.json": json_bytes(manifest),
                "source-release.json": json_bytes(snapshot)}
    if engine_snapshot is not snapshot:
        contents["engine-source-release.json"] = json_bytes(engine_snapshot)
    if component_review is not None:
        contents["component-engine-review.json"] = json_bytes(component_review)
    from scripts.campaign import campaign_lock

    compatibility = "docs/COMPATIBILITY.md"
    # Metadata discovery/planning can be slow. Re-read only at commit, under the same lock intake and updates use.
    # Every campaign-dependent refusal precedes even a destination reservation: a refused draft leaves no output.
    with campaign_lock(root):
        _check_frozen_strata_releases(root, snapshot, engine_snapshot)
        check_frozen_client(root, omp_tag, omp_commit, omp_tag_object, omp_assets)
        if profile_path.exists() or release_dir.exists():
            if (not profile_path.is_file() or profile_path.read_bytes() != json_bytes(data)
                    or not release_dir.is_dir()
                    or {p.name for p in release_dir.iterdir()} != set(contents)
                    or any(not (release_dir / name).is_file() or (release_dir / name).read_bytes() != content
                           for name, content in contents.items())):
                raise Incomplete("profile or release ledger already exists with different bytes; nothing overwritten")
        else:
            # Reserve both destinations before writing; never open an existing file for replacement.
            release_dir.mkdir()
            try:
                with profile_path.open("xb") as target:
                    target.write(json_bytes(data))
            except BaseException:
                release_dir.rmdir()  # Only the empty directory just reserved by this invocation.
                raise
            for name, content in contents.items():
                with (release_dir / name).open("xb") as target:
                    target.write(content)
        atomic_write_bytes(root / compatibility, render_compatibility.render(root).encode("utf-8"))
    return {"profile": f"profiles/{profile.id}.json", "fingerprint": profile.fingerprint,
            "manifest": f"releases/{profile.id}/manifest.json", "gates": {"not_run": len(ledger["gates"])},
            "compatibility": compatibility,
            "planning": plan, "stock_plan": stock_setup_plan, "host_floors": host_floors, "dropped_stock_tips": dropped,
            "source_release": snapshot, "dependency_review": dependencies,
            **({"engine_source_release": engine_snapshot} if engine_snapshot is not snapshot else {}),
            **({"component_engine_review": component_review} if component_review is not None else {}),
            "tag_object_shas": {name: sha for name, sha in (("strata", strata_tag_object), ("omp", omp_tag_object))
                                if sha is not None},
            "omp_declared_context": data["omp"]["context_window"] - CONTEXT_SAFETY_TOKENS}


def inventory_cards(document):
    """Read a sanitized list or the complete schema-1 inventory command's document."""
    if isinstance(document, list):
        return document
    # The producer's "complete" means every required identity and capacity fact is present; "missing" can then hold
    # only advisory gaps (PCIe link or compute-mode fields a driver does not report), which planning never reads.
    if (not isinstance(document, dict) or type(document.get("schema_version")) is not int
            or document["schema_version"] != 1 or document.get("complete") is not True
            or not isinstance(document.get("gpus"), list)):
        raise Incomplete("GPU inventory document must be schema 1 and complete")
    cards = []
    for card in document["gpus"]:
        if not isinstance(card, dict):
            raise Incomplete("GPU inventory contains an invalid card")
        cards.append({key: card.get(key) for key in ("index", "name", "arch", "pci_bus_id", "display_attached")}
                     | {"vram_mib": card.get("memory_total_mib")})
    return cards


def gpus_arg(text):
    """argparse type for stock-ranked --gpus all or I,J,... selection."""
    if text == "all":
        return text
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:,(?:0|[1-9][0-9]*))+", text):
        raise argparse.ArgumentTypeError("all or two or more comma-separated nonnegative GPU indices")
    return [int(index) for index in text.split(",")]


def gpu_roles_arg(text):
    """argparse type for stock --gpu-roles I=main,J=helper,...: one Main, the rest Helpers (Off cards are not named)."""
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)=(?:main|helper)(?:,(?:0|[1-9][0-9]*)=(?:main|helper))+", text):
        raise argparse.ArgumentTypeError("I=main,J=helper,...: two or more cards, each Main or Helper")
    roles = {int(i): role for i, role in (item.split("=") for item in text.split(","))}
    if len(roles) != text.count(",") + 1:
        raise argparse.ArgumentTypeError("each card once")
    return roles


def layer_split_arg(text):
    """argparse type for stock --layer-split: auto, or the second card's first layer (two cards)."""
    if not re.fullmatch(r"auto|[1-9][0-9]?", text):
        raise argparse.ArgumentTypeError("auto, or one split point such as 32")
    return text


def pipeline_windows_arg(text):
    if text not in ("2", "stock"):
        raise argparse.ArgumentTypeError("2 or stock (drop the carried pin)")
    return 2 if text == "2" else text


def cpu_cores_arg(text):
    """argparse type for --cpu-cores P,E: a hybrid CPU's performance and efficiency physical core counts."""
    match = re.fullmatch(r"([1-9]\d{0,2}),([1-9]\d{0,2})", text)
    if not match:
        raise argparse.ArgumentTypeError("P,E: two positive core counts (omit the option when all cores are alike)")
    return int(match[1]), int(match[2])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    news = sub.add_parser("report", help="JSON stdout; human summary stderr; exit 0/3/4")
    news.add_argument("--strata-src", type=Path)
    news.add_argument("--pinned-strata-tag")
    selection = news.add_mutually_exclusive_group()
    selection.add_argument("--strata-tag")
    selection.add_argument("--candidate-only", metavar="TAG",
                           help="anonymous selected-release report; requires --from/--strata-src; skips all news sweeps")
    news.add_argument("--from", dest="predecessor", type=Path, help="candidate-only immutable predecessor profile")
    news.add_argument("--platform", default="windows-x86_64")
    news.add_argument("--backend", default="cuda")
    news.add_argument("--variant", choices=("cuda12", "cuda13"))
    news.add_argument("--anonymous", action="store_true", help="never read tokens or invoke gh auth token")
    news.add_argument("--no-github-api", action="store_true", help="candidate-only public Git + checksum-verified release downloads")
    news.add_argument("--engine-archive", type=Path, help="download/reverify the selected engine here in --no-github-api mode")
    create = sub.add_parser("draft", help="append-only unqualified profile and ledger; exit 0/2")
    create.add_argument("--anonymous", action="store_true", help="never read tokens or invoke gh auth token")
    create.add_argument("--no-github-api", action="store_true", help="public Git + release downloads; reuse unchanged predecessor OMP")
    create.add_argument("--from", dest="predecessor", type=Path)
    create.add_argument("--strata-tag", "--release", dest="strata_tag")
    create.add_argument("--omp-tag")
    create.add_argument("--id", dest="profile_id")
    create.add_argument("--strata-src", type=Path, help="read-only tagged Strata checkout")
    create.add_argument("--allow-prerelease", action="store_true", help="explicit owner-selected prerelease intake")
    create.add_argument("--check", action="store_true", help="print frozen metadata/asset selection; no writes or downloads")
    create.add_argument("--platform", default="windows-x86_64")
    create.add_argument("--backend", default="cuda")
    create.add_argument("--variant", choices=("cuda12", "cuda13"), help="explicit component variant, not host qualification")
    create.add_argument("--engine-archive", type=Path, help="local stable cuda13 tarball; --no-github-api can download it here")
    create.add_argument("--family")
    create.add_argument("--model")
    create.add_argument("--low-ram", choices=("on", "off"),
                        help="explicit stock setup low-RAM choice (carried forward); on is reviewed only for "
                             "the reviewed RTX 5090 qwen IQ3_S screen")
    create.add_argument("--context", type=int)
    create.add_argument("--ram-gib", dest="ram", type=float, help="planning RAM, not the profile's floor")
    create.add_argument("--vram-gib", dest="vram", type=float, help="single-GPU planning only")
    create.add_argument("--gpu-inventory", type=Path, help="sanitized GPU list or complete inventory JSON document")
    create.add_argument("--gpus", type=gpus_arg, help="all or I,J,... in stock gpu_rank order; requires --gpu-inventory")
    create.add_argument("--gpu-roles", type=gpu_roles_arg, metavar="I=main,J=helper",
                        help="stock --gpu-roles instead of --gpus: Helpers by card number, then the Main card last")
    create.add_argument("--layer-split", type=layer_split_arg,
                        help="stock --layer-split: auto (default) or one manual split point for two cards in stock order")
    create.add_argument("--cpu-cores", type=cpu_cores_arg, metavar="P,E",
                        help="the host's performance and efficiency physical cores as stock setup's cpu_cores() "
                             "counts them (hybrid CPUs; omit when all cores are alike)")
    create.add_argument("--calibration", type=Path,
                        help="stock tools/calibrate.py's printed JSON for the --from profile's install")
    create.add_argument("--calibration-host", help="public label of the host it was measured on")
    create.add_argument("--calibration-date", help="measurement date, YYYY-MM-DD")
    create.add_argument("--parallel", type=int, metavar="N",
                        help="stock setup --parallel N batch slots (refused unless stock recommends N for the card; "
                             "1 = one at a time); default: the predecessor's")
    create.add_argument("--stock-tips", action="store_true",
                        help="pin the engine flags stock setup's printed host recommendations name for the planning "
                             "host (kept from a predecessor that pins them)")
    create.add_argument("--pipeline-windows", type=pipeline_windows_arg, choices=(2, "stock"),
                        help="pin stock's decode-capable two-verifier pipeline on a multi-card layer split, without "
                             "batch slots (carried forward); stock drops a carried pin")
    create.add_argument("--drafting", choices=("dflash2", "stock"),
                        help="pin stock DFlash2 alone with offline verified inputs (carried forward); "
                             "stock drops a carried choice")
    create.add_argument("--undeclared-tool-calls", choices=("call",),
                        help="pin stock's call handling for undeclared tools (absent: stock default text)")
    create.add_argument("--dflash2-pack", choices=("tuned", "stock"),
                        help="pin stock's tuned DFlash2 release pack (carried forward); stock drops a carried tuned pin")
    create.add_argument("--draft-conf", metavar="VALUE",
                        help="pin a reviewed stock CUDA DFlash2 confidence through user_args on a named DFlash2 base "
                             "(carried forward; other drafter flags stay stock's)")
    create.add_argument("--ple-io", choices=("direct", "stock"),
                        help="pin stock engine 0.1.52+ PLE direct SSD reads instead of automatic RAM residency "
                             "(kept from a predecessor that pins it); stock drops a carried pin")
    batch_mtp_choice = create.add_mutually_exclusive_group()
    batch_mtp_choice.add_argument("--batch-mtp", action="store_true", default=None,
                                  help="pin stock engine 0.1.54+ per-slot MTP on one card with 2+ batch slots "
                                       "(kept from a predecessor that pins it)")
    batch_mtp_choice.add_argument("--drop-batch-mtp", dest="batch_mtp", action="store_const", const="stock",
                                  help="drop a carried per-slot MTP pin before choosing named DFlash2")
    create.add_argument("--trim-stage-weights", action="store_true", default=None,
                        help="pin stock per-stage dense weights on a two-card manual layer split "
                             "(kept from a predecessor that pins it)")
    create.add_argument("--engine-env", action="append", choices=tuple(ENGINE_ENV_GROUPS),
                        help="pin a complete reviewed stock engine environment group in config env (carried forward)")
    create.add_argument("--drop-engine-env", action="append", choices=tuple(ENGINE_ENV_GROUPS),
                        help="drop a carried reviewed group, for example parallel_stack when selecting --parallel 1")
    create.add_argument("--comparison-only", action="store_true",
                        help="label this draft a comparison-only quality-first candidate; no qualification claims")
    create.add_argument("--kv-streaming", choices=("off",),
                        help="pin stock setup --kv-streaming off on one card (carried forward)")
    create.add_argument("--kv-grow", action="store_true", default=None,
                        help="pin stock valueless --kv-grow beside --kv-streaming off on one card (carried forward)")
    create.add_argument("--python-lock",
                        help="repository lock under locks/ that replaces the predecessor's when stock requirements.txt "
                             "or consumed runtime inputs changed; pin those requirements, reviewed transitives and CUDA_WHEELS")
    q4 = sub.add_parser("draft-qwen4", help="append-only unqualified stock Qwen4 profile and optional Studio route")
    q4.add_argument("--from", dest="predecessor", type=Path, required=True, help="the card's v0.2.27 Qwen4 131K profile")
    q4.add_argument("--strata-tag", required=True)
    q4.add_argument("--strata-src", type=Path, required=True, help="read-only Strata checkout at --strata-tag")
    q4.add_argument("--omp-tag", required=True)
    q4.add_argument("--engine-archive", type=Path, help="local reviewed q4-lite archive (required for v0.2.28)")
    q4.add_argument("--context", type=int, default=131072, help="context in tokens (default: 131072)")
    q4.add_argument("--parallel", type=int, default=1, metavar="N", help="pinned request slots (default: 1)")
    q4.add_argument("--studio-route", action="store_true", help="also draft the single-server RTX PRO 6000 Studio route")
    q4.add_argument("--anonymous", action="store_true", help="never read tokens or invoke gh auth token")
    q4.add_argument("--no-github-api", action="store_true", help="public Git and checksum-verified OMP release downloads")
    args = parser.parse_args(argv)
    anonymous = args.anonymous or args.no_github_api or (args.command == "report" and args.candidate_only)
    api = API(token=None if anonymous else auth_token(), allow_github=not args.no_github_api)
    scratch, downloads = None, None
    try:
        if args.no_github_api:
            if args.command == "report" and not args.candidate_only:
                raise Incomplete("--no-github-api requires --candidate-only for report; no global news fallback")
            scratch = tempfile.TemporaryDirectory(prefix="strata-release-downloads-")
            downloads = (DownloadInventory(scratch.name) if args.command == "draft-qwen4" else
                         DownloadInventory(scratch.name, platform=args.platform, backend=args.backend,
                                           variant=args.variant, engine_archive=args.engine_archive))
        elif args.command == "report" and args.engine_archive is not None:
            raise Incomplete("report --engine-archive requires --no-github-api")
        if args.command == "report":
            if args.candidate_only:
                if args.pinned_strata_tag:
                    raise Incomplete("--candidate-only takes its predecessor pin from --from, not --pinned-strata-tag")
                result = candidate_report(api, ROOT, args.predecessor, strata_tag=args.candidate_only,
                                          strata_src=args.strata_src, platform=args.platform,
                                          backend=args.backend, variant=args.variant, downloads=downloads)
            else:
                if args.predecessor or args.variant:
                    raise Incomplete("--from and --variant require --candidate-only for report")
                result = report(api, ROOT, json.loads((ROOT / "upstream-watch.json").read_text()),
                                strata_src=args.strata_src, pinned_tag=args.pinned_strata_tag, strata_tag=args.strata_tag)
            print(json.dumps(result, indent=2))
            component_check = result.get("checklist", {}).get("component_engine")
            if component_check is not None:
                print(component_check["summary"], file=sys.stderr)
            count = sum(len(r.get("newer", [])) for r in result["releases"].values())
            print(f"{'INCOMPLETE' if not result['complete'] else 'NEWS' if result['news'] else 'NO NEWS'}: "
                  f"{count} newer releases; {len(result['tracked'])} tracked items; {len(result['errors'])} errors", file=sys.stderr)
            return result["exit_code"]
        kwargs = vars(args).copy()
        kwargs.pop("command")
        kwargs.pop("anonymous")
        kwargs.pop("no_github_api")
        kwargs["downloads"] = downloads
        result = (draft_qwen4 if args.command == "draft-qwen4" else draft)(api, ROOT, **kwargs)
        print(json.dumps(result, indent=2))
        print("Metadata check only; no files or binaries written." if getattr(args, "check", False) else
              "Draft created; all gates not_run, no receipts inherited.", file=sys.stderr)
        return 0
    except (Incomplete, OSError, ValueError, KeyError, TypeError, StopIteration, NameError) as exc:
        # No raw OS paths, payloads, credentials or subprocess stderr in public output.
        message = str(exc) if isinstance(exc, Incomplete) else type(exc).__name__
        print(json.dumps({"complete": False, "error": message}))
        return 4 if args.command == "report" else 2
    finally:
        if scratch is not None:
            scratch.cleanup()


_QWEN4_SOURCE_REVIEWS_0_2_27 = {
    "setup.py": "f7bb0c9b665c8f0199b7be18ab6e07c0eb0f6c152bc45ca37177538f628d974c",
    "strata_control/qwen4_family.py": "74bbf5b279f84211fe29aa266856b5e16204026fbf0b3b5960e794836ec4d229",
    "strata_control/qwen4_fit.py": "eae2f6dab5fa34e858f5745af0b46f7077dcb03c72dc7ecc70be026b85d831cc",
    "strata_control/shape_engine.py": "661814c2848be4cf57bcad702f8852f06f10532920dacc05c5265236ddb606cf",
    "strata_control/engine_component.py": "5e54e23e5d0e911485d5d53dd49e43556dce5f3eb8a14dc1119803584eb9dc7b",
    "strata_control/feed.py": "26acd8fa1a54299cf8b6bec555901bb7238f632fd7f2d9e03eef6aad9a068067",
    "strata_control/updater.py": "112ddf2b1eb32c26b96da7cce2859a4a6b584dfa29822455f28e6a49b4d3032a",
    "strata_cli/update_cmd.py": "efe324be33fe49dd88f381551f6b61a6d8c30deb257851c47a2fe44604189b25",
    "strata_control/transfer.py": "06084632f5abb264dd39068adc853ce974ee2c82d3fb22e60acb80b8a71be204",
    "serve/server_parts/engines.py": "4ef9f5aad7d31b3c9e0982789e1c76d8d49cf0fd17584a075c9583e6a081bf36",
    "tools/strata_tokenizer.py": "72b57931106bf620a067be83ee0bc87a3104924b5d2cabbd1acee175e34b0fe3",
    "serve/qwen4_kind.py": "3f1a2fb2e30ec3b930211dc993750c0d5a7599309d277309eae5d76192b79123",
    "serve/qwen4_dialect.py": "eb7dd0b0dbf12bcc564a3978c8492b263aff2297807b5176da6be66ea25b423e",
    "serve/server.py": "14e6f65285423dcdf5055319d52c7ee79261ec2a3ace0f9c615ef6106f777f09",
    "serve/frontend.py": "8ab6da79b8349f5adf5a63f5b90fd72b052ceb2898a3c27aa76e4f82dc0c43fd",
    "strata_control/user_args.py": "50990c336ee1ea1d63ce8f3f556824631fe5a7b201525bb82f63d163d5a2ee4e",
}

QWEN4_SOURCE_REVIEWS = {
    "v0.2.27": _QWEN4_SOURCE_REVIEWS_0_2_27,
    "v0.2.28": _QWEN4_SOURCE_REVIEWS_0_2_27 | {
        "setup.py": "bd0bffcab45a027b9c7a0b5fc10b807407acdc60bdebb809783dea9b937e1881",
        "strata_control/qwen4_family.py": "ef4d2c686b6a7d44ec3929f49144886ebea60dd72521dfcc807fa2d325859f57",
        "strata_control/qwen4_fit.py": "75359b29d45862aaa7d544ec0781dfb587ca73c371d48bd59b097d5d2167a108",
        "strata_control/feed.py": "7b55bd4d14f19eae5a6a491afd7f78c66e979a22a40e7d3b1c2b0886598d7541",
        "strata_control/updater.py": "98c1fcd6320a24d5d631b99d9db254ea848478ea040f033ede64a50ace3090a9",
        "serve/qwen4_kind.py": "143a1058edeefcab0e264c7eaee00368bd70586225391762148d8a2a0c508291",
        "strata_control/state_epoch.py": "5636af61082e78f209edf5a91626e03e813619514955a99d4d3151165aff8738",
        "strata_control/prepared_files.py": "b33ecff7dd850267fa623e6b26903f284a56b66696c7c2d8460634767d0a2e08",
        "tools/download_source.py": "9928a1fed767b2f5e43042ae1888006362eecbb895e91efca15a0c30eb12725f",
        "strata_control/atomic.py": "694ccad37b34150c747c4bd54baef8bd4c5f751b8dc31b54d2abeee9afc8bd01",
        "strata_control/runtime.py": "1ec915a0f2eee06895083302dbf67d942cdab2e9a5a612dc717a554dfcf033ce",
        "strata_control/presets.py": "c803e8207bb92a9431df5cb0d0f00ed980404e4a8c4fef98b6bd4d5421a777eb",
    },
}

# The GGUF route's preparation tools and the server's drafter choice at v0.2.28 (omp_strata/qwen4_gguf.py): the tools
# install runs on the publisher's file, their GGUF reader/writer/quantizer closure, and drafting.apply, which keeps an
# explicit `--mtp` for a model name outside the Qwen3.8 drafter table when "drafting" is "mtp".
QWEN4_GGUF_SOURCE_REVIEWS = {
    "v0.2.28": {
        "tools/qwen4_split_gguf.py": "47d3336fa88719af5a1954c1d527233ac949ef7c728db4de1f1b996d149d9423",
        "tools/iq_pack.py": "a90c9c1d31dff9fe6d2a4535b012e44dd3ca353f0b8f6980bd8b1c16cc41073c",
        "tools/qwen4_mtp_rt.py": "d180f88c12c9ffdfbb18cb553a05664798104bb3b66b4c98058f822fe78f2109",
        "tools/mtp_pack.py": "f6fc98de80e72c66a16be7a0d0867a8c42875ffdec5de52ed21622f13c241183",
        "tools/_paths.py": "6c6e3921e47270bbb1587e020448ee27b30c867e7053fb56f635a327ba94f5a6",
        "tools/strata_gguf.py": "abe8a30fbc4f98e57e7e8f29d1547d13e10361a895ba6016d1792f79b33d82bf",
        "tools/strata_gguf_core.py": "cfabf1986429dafeac6e063754c4bea4917624dcc11239e0fa7471d1b672a040",
        "tools/strata_quants.py": "704823de5208470204e58acb348c73f03ec0164b5a5c2adca1cf7754c0c31350",
        "tools/strata_quant_tables.py": "e3ed459fe41278eb1f152c4cc896331ca79b98a0d45a2824215add271aec4bb5",
        "tools/gguf_reader.py": "493e01ec5020db5f39397e3d4c99bd25e5c5743710ce56ff22cc21f55d6909e5",
        "tools/exit_with_parent.py": "fa574ae3b291864d8da3afb28a952d71a298edc2580bb3cab92d75f5c3e57ef6",
        "strata_control/drafting.py": "3c0705c8995d7880f7c926aa524b5bcc0d1e8d23e3f95beb113cdff01a33e827",
    },
}

COMPONENT_ENGINE_SOURCE_REVIEWS[("0.2.27", "strata-q4-lite")] = {
    "kind": "diff", "build_commit": "4b13772d7b0a",
    "allowed": frozenset({"engine/CMakeLists.txt", "engine/src/kernels/cuda/verify_kernels.cu"}),
}
COMPONENT_ENGINE_SOURCE_REVIEWS[("0.2.28", "strata-q4-lite")] = {
    "kind": "diff", "release_commit": "e654c31512de7dce66cd767c210ffb28d8e26fb9",
    "build_commit": "ecd2427a19c2", "build_id": "ecd2427a19c2+cuda13.0",
    "archive": "strata-q4-lite-0.1.75.1-windows-x86_64-cuda-cuda13.tar.gz",
    "archive_sha256": "09c07620d847c1baa2b82956fbd83fad15fd3d1831e06f42c0945c7934c5ab10",
    "manifest_sha256": "88c1672f600cb39c937aad4e8f1650341429a460cfb89294616ceb8b5e03a68b",
    "member": "strata-q4-lite.exe",
    "allowed": frozenset({
        "engine/CMakeLists.txt",
        "engine/include/strata/ling32/ling32_vision.hpp",
        "engine/include/strata/spec/suffix_drafter.hpp",
        "engine/metal/CMakeLists.txt",
        "engine/metal/tests/test_prompt_workspace.py",
        "engine/src/kernels/cuda/qsa_prompt_attn.cu",
        "engine/src/ling32/ling32_vision.cpp",
        "engine/src/ling32/ling32_vision_gpu.cu",
        "engine/src/program/generate.cpp",
        "engine/src/q4lite/CMakeLists.txt",
        "engine/src/q4lite/q4_draft.cpp",
        "engine/src/q4lite/q4_draft.hpp",
        "engine/src/q4lite/q4_draft_sim.cpp",
        "engine/src/q4lite/q4_draft_test.cpp",
        "engine/src/q4lite/q4_engine.cu",
        "engine/src/q4lite/q4_engine.hpp",
        "engine/src/q4lite/q4_gdn.cu",
        "engine/src/q4lite/q4_hc.cu",
        "engine/src/q4lite/q4_main.cpp",
        "engine/src/q4lite/q4_mtp.cu",
        "engine/src/q4lite/q4_mtp.hpp",
        "engine/src/q4lite/q4_mtp_reserve.hpp",
        "engine/src/q4lite/q4_serve.hpp",
        "engine/src/q4lite/q4_serve_batch.hpp",
        "engine/src/q4lite/q4_spec.cu",
        "engine/src/q4lite/q4_spec.hpp",
        "engine/src/q4lite/q4_vision.hpp",
        "engine/src/q4lite/sycl/port/q4_engine.cu",
        "engine/src/q4lite/sycl/port/q4_mixers_fn.cu",
        "engine/src/q4lite/sycl/port/q4_stageprof.hpp",
        "engine/src/q4lite/sycl/port/sycl/q4_sy_attn.cpp",
        "engine/src/q4lite/sycl/port/sycl/q4_sy_gdn.cpp",
        "engine/src/spec/suffix_drafter.cpp",
        "engine/tests/q4lite/q4_mtp_reserve_test.cpp",
        "engine/tests/q4lite/q4_vision_client.py",
        "engine/tests/q4lite/q4_vision_gate.sh",
        "engine/tests/q4lite/q4_vision_prompt_test.cpp",
        "engine/tests/q4lite/q4_vision_speed.py",
    }),
    "present": dict.fromkeys(("mixers state arena", "VRAM reserve", "q4lite-usage", "batch_slots=",
                              "PLE table: %s in RAM", "chunks from free card memory", "MTP drafter off",
                              "stay in the model file", "forward_spec: speculative windows run in slot 0 only"), 1),
    "absent": ("chunks taken from the experts",),
}


def qwen4_source_reviews(tag, *, gguf=False):
    try:
        reviews = QWEN4_SOURCE_REVIEWS[tag]
    except KeyError:
        raise Incomplete(f"no reviewed stock Qwen4 sources for {tag}") from None
    if not gguf:
        return reviews
    try:
        return reviews | QWEN4_GGUF_SOURCE_REVIEWS[tag]
    except KeyError:
        raise Incomplete(f"no reviewed stock Qwen4 GGUF-route sources for {tag}") from None


def qwen4_source_review(control_root, tag, *, gguf=False):
    """Full AST, not just the two entry points: includes setup main, all setup helpers and server engine_args."""
    for name, digest in qwen4_source_reviews(tag, gguf=gguf).items():
        try:
            actual = reviewed_hash(ast.parse((control_root / name).read_text(encoding="utf-8")))
        except (OSError, SyntaxError, UnicodeError):
            raise Incomplete(f"stock Qwen4 path unreadable: {name}") from None
        if actual != digest:
            raise Incomplete(f"stock Qwen4 path changed: {name}")


_QWEN4_CARD_LABELS = {
    "NVIDIA GeForce RTX 3090": "rtx3090",
    "NVIDIA GeForce RTX 5090": "rtx5090",
    "NVIDIA RTX PRO 6000 Blackwell Workstation Edition": "rtxpro6000",
}
_QWEN4_CONTEXT_LABELS = {131072: "131k", 262144: "262k", 524288: "512k", 1048576: "1m"}
_QWEN4_OMP_ASSETS = {"windows-x64": "omp-windows-x64.exe", "darwin-arm64": "omp-darwin-arm64",
                    "linux-x64": "omp-linux-x64"}


def qwen4_draft_files(stock, base, gpu_model, *, strata_tag="v0.2.27", context=131072, parallel=1,
                      omp=None, engine_archive=None, root=ROOT):
    """Verify the reviewed stock sources and return unqualified server draft bytes."""
    from omp_strata import qwen4

    qwen4_source_reviews(strata_tag)
    row = qwen4.tuple_row(strata_tag)
    if (base["strata"]["commit"] != qwen4.COMMIT or base["omp"]["tag"] != "v19.4.4"
            or git(stock, "rev-parse", "HEAD").strip() != row.commit):
        raise Incomplete("Qwen4 drafts require the admitted v0.2.27 predecessor and a checkout at the reviewed tag commit")
    if type(context) is not int or context not in row.contexts:
        raise Incomplete(f"Qwen4 {strata_tag} does not admit a {context}-token context")
    if type(parallel) is not int or parallel < 1 or (not row.slots and parallel != 1):
        raise Incomplete(f"Qwen4 {strata_tag} does not admit {parallel} request slots")
    if gpu_model not in qwen4.CARDS:
        raise Incomplete("Qwen4 drafts require a reviewed GPU model")
    review = _component_engine_review_entry(strata_tag, COMPONENT_ENGINE_SOURCE_REVIEWS, qwen4.COMPONENT_ID)
    qwen4_source_review(stock / "terminal", strata_tag)
    artifacts = qwen4.artifacts(strata_tag)
    if "archive" in review:
        if engine_archive is None:
            raise Incomplete(f"Qwen4 {strata_tag} drafting requires --engine-archive {row.package}")
        try:
            component = inspect_archive(engine_archive, artifacts["engine_archive"], format=Q4LITE_FORMAT)
        except IntegrityError:
            raise Incomplete(f"Qwen4 {strata_tag} engine archive failed verification") from None
        if component["engine_version"] != row.engine_version or component["pin"] != row.component:
            raise Incomplete("Qwen4 engine component manifest differs from the reviewed tuple")
        review_component_engine(stock, strata_tag, row.commit, component, engine_archive, component_id=qwen4.COMPONENT_ID)
    else:
        for tag in (strata_profile.engine_release_tag(strata_tag, qwen4.COMPONENT_ID), strata_tag):
            _review_component_engine_source(stock, tag, review["build_commit"], allowed=review["allowed"])
    host = dict(base["host"])
    build, gpu, display = qwen4.CARDS[gpu_model]
    card, = (c for c in gpu_requirements(host) if c["gpu_model"] == gpu_model)
    if card["gpu_index"] != gpu or card.get("display_attached", False) != display:
        raise Incomplete("Qwen4 card does not match predecessor GPU ordinal and display role")
    host.pop("gpus", None)
    host.update(gpu_model=gpu_model, gpu_index=gpu, display_attached=display,
                min_gpu_vram_mib=card["min_gpu_vram_mib"], min_free_disk_gib=90)
    omp = base["omp"] if omp is None else omp
    label = _QWEN4_CARD_LABELS[gpu_model]
    slots_token = f"-slots{parallel}" if parallel > 1 else ""
    pid = (f"win11-{label}-qwen4-{build.lower()}-pleq8-mtp-{_QWEN4_CONTEXT_LABELS[context]}{slots_token}"
           f"-strata{strata_tag.removeprefix('v')}-omp{omp['version']}")
    capacity = ("one text sequence" if (strata_tag, omp["tag"], context) == (qwen4.TAG, "v19.4.4", qwen4.CONTEXT) else
                f"{context:,}-token context, {parallel} request slot{'s' if parallel != 1 else ''}")
    data = {"profile_id": pid, "schema_version": 1, "status": "draft", "host": host,
            "description": f"Stock Qwen4-35B-A3B {build} on {gpu_model}, native Windows, {capacity}, "
                           "PLE Q8_0, int8 KV and stock MTP Auto. No inherited hardware qualification.",
            "strata": {"repository": base["strata"]["repository"], "tag": strata_tag, "commit": row.commit,
                       "engine_version": row.engine_version, "engine_component": row.component,
                       "artifacts": artifacts, "model_name": qwen4.model_name(build),
                       "expected_engine_flags": qwen4.stock_flags(context), "undeclared_tool_calls": "call",
                       "python_lock": base["strata"]["python_lock"],
                       "setup_args": qwen4.setup_args(build, gpu, context, parallel=parallel if row.slots else None)},
            "omp": {**omp, "context_window": context}, "model": qwen4.model_pin(build),
            "server": {**base["server"], "ready_timeout_s": 900}, "capabilities": base["capabilities"]}
    errors = validate(data)
    if errors:
        raise Incomplete("draft profile rejected: " + "; ".join(errors))
    profile = Profile(Path("profiles") / f"{pid}.json", data)
    prepared = "2026-12-04" if strata_tag == qwen4.TAG else git(stock, "show", "-s", "--format=%cs", row.commit).strip()
    ledger = read_json(root / "docs/handoff/2026-09-30/acceptance_matrix.json")
    ledger.update(prepared_date=prepared, profile_id=pid, profile_fingerprint=profile.fingerprint, execution_performed=False)
    for gate in ledger["gates"]:
        gate.update(status="not_run", receipts=[], receipt_paths=[], note=None)
    return _qwen4_release_files(profile, ledger, data["capabilities"], ["Draft: no gate has run on this tuple yet."])


def _qwen4_release_files(subject, ledger, capabilities, blockers):
    path, release = subject.path.as_posix(), f"releases/{subject.id}"
    ledger_bytes = json_bytes(ledger)
    manifest = {"schema_version": 1, "candidate_id": subject.id, "status": "draft",
                "profile": {"path": "../../" + path, "fingerprint": ledger["profile_fingerprint"]},
                "qualification": {"ledger": "qualification.json", "ledger_sha256": sha256_bytes(ledger_bytes)},
                "capabilities": capabilities, "claims": {"comparative_claims": False, "engine_only_comparison": False},
                "install": {"generated_files": [], "runtime_identity_sha256": None}, "publication_authorized": False,
                "blockers": blockers}
    if isinstance(subject, strata_profile.ClientRoute):
        manifest["kind"] = "client-route"
    return {path: json_bytes(subject.data), release + "/manifest.json": json_bytes(manifest),
            release + "/qualification.json": ledger_bytes}


def _qwen4_studio_route_files(profile, *, local_port=18191):
    rid = "client-" + profile.id.removeprefix("win11-")
    label = "rtxpro6000-win-a"
    data = {"schema_version": 1, "kind": "client-route", "profile_id": rid, "status": "draft",
            "members": [{"label": label, "local_port": local_port, "server_profile": profile.id,
                         "server_fingerprint": profile.fingerprint}],
            "roles": dict.fromkeys(CHAT_ROLES, label), "agents": {}}
    route = strata_profile.ClientRoute(Path("routes") / f"{rid}.json", data, {label: profile})
    gate = gate_inventory()["G23"] | {
        "required": "always", "title": "Authenticated remote OMP route",
        "pass_condition": "Every route member passes auth, tunnel failure, transcript resume and client/server restart "
                          "checks; server qualification remains independent.",
        "status": "not_run", "receipts": [], "receipt_paths": [],
        "note": "Draft route; G23 has not run. It needs an operator-approved window on the server host.",
    }
    ledger = {"schema_version": 1, "profile_id": route.id, "profile_fingerprint": route.fingerprint, "gates": [gate]}
    caps = {key: key == "remote_client" for key in profile.data["capabilities"]}
    return _qwen4_release_files(route, ledger, caps, [
        "G23 has not run: no real-host tunnel, failure or restart proof from a client.",
        "Each referenced server keeps its own independent qualification; this route inherits none of its evidence.",
    ])


def qwen4_gguf_draft_files(profile, *, root=ROOT, local_port=18192):
    """Unqualified ledgers for a reviewed OpenUncensored GGUF profile and its Studio route (all gates not_run)."""
    from omp_strata import qwen4

    if not qwen4.is_gguf(profile.data):
        raise Incomplete("not an OpenUncensored GGUF profile")
    qwen4_source_reviews(profile.data["strata"]["tag"], gguf=True)
    ledger = read_json(root / "docs/handoff/2026-09-30/acceptance_matrix.json")
    ledger.update(prepared_date="2026-12-06", profile_id=profile.id, profile_fingerprint=profile.fingerprint,
                  execution_performed=False)
    for gate in ledger["gates"]:
        gate.update(status="not_run", receipts=[], receipt_paths=[], note=None)
    server = _qwen4_release_files(profile, ledger, profile.data["capabilities"],
                                  ["Draft: no gate has run on this tuple yet."])
    return server, _qwen4_studio_route_files(profile, local_port=local_port)


def _write_qwen4_drafts(root, *drafts):
    """Preflight both candidates before reserving either; keep an existing complete draft byte-for-byte."""
    pending = []
    for draft_files in drafts:
        files = {root / name: content for name, content in draft_files.items()}
        release = next(path.parent for path in files if path.name == "manifest.json")
        if release.exists() or release.is_symlink() or any(path.exists() or path.is_symlink() for path in files):
            if (release.is_symlink() or not release.is_dir()
                    or set(release.iterdir()) != {path for path in files if path.parent == release}
                    or any(path.is_symlink() or not path.is_file() or path.read_bytes() != content
                           for path, content in files.items())):
                raise Incomplete("profile, route or release ledger already exists with different bytes; nothing overwritten")
        else:
            pending.append((release, files))
    with ExitStack() as rollback:
        for release, files in pending:
            release.mkdir()
            rollback.callback(release.rmdir)
            for path, content in files.items():
                with path.open("xb") as target:
                    rollback.callback(path.unlink)
                    target.write(content)
        rollback.pop_all()


def draft_qwen4(api, root, predecessor, *, strata_tag, strata_src, omp_tag, context, parallel,
                engine_archive=None, studio_route=False, downloads=None):
    from omp_strata import qwen4
    from scripts.campaign import campaign_lock

    qwen4_source_reviews(strata_tag)
    original = load(predecessor)
    base = original.data
    if (not qwen4.is_pinned(base) or base["strata"]["tag"] != qwen4.TAG
            or base["strata"]["setup_args"]["context"] != qwen4.CONTEXT or base["omp"]["tag"] != "v19.4.4"):
        raise Incomplete("--from must be the card's Qwen4 131K v0.2.27 / OMP v19.4.4 profile")
    gpu_model = base["host"]["gpu_model"]
    if studio_route and _QWEN4_CARD_LABELS[gpu_model] != "rtxpro6000":
        raise Incomplete("--studio-route requires the RTX PRO 6000 Qwen4 predecessor")
    if not omp_tag.startswith("v") or prerelease_tag(omp_tag):
        raise Incomplete("--omp-tag must be a stable stock OMP release tag (vMAJOR.MINOR.PATCH)")
    repo = REPOS["omp"]
    resolve = downloads.resolve_tag if downloads is not None else api.commit
    omp_commit, tag_object = resolve(repo, omp_tag)
    prior = base["omp"]
    if omp_tag == prior["tag"]:
        if omp_commit != prior["source_commit"]:
            raise Incomplete("OMP git tag differs from the predecessor's immutable source pin")
        assets = {pin["file"]: pin for pin in prior["artifacts"].values()}
        omp = prior
    else:
        names = tuple(_QWEN4_OMP_ASSETS.values())
        assets = (api.assets(repo, omp_tag, names) if downloads is None else downloads.omp_assets(omp_tag, names))
        # Both paths verify the same published pin, so the transport does not change the profile fingerprint.
        omp = prior | {"tag": omp_tag, "version": omp_tag.removeprefix("v"), "source_commit": omp_commit,
                       "artifacts": {platform: assets[name] | {"sha256_source": f"GitHub release SHA-256 for {repo} {omp_tag}"}
                                     for platform, name in _QWEN4_OMP_ASSETS.items()}}
    server = qwen4_draft_files(strata_src, base, gpu_model, strata_tag=strata_tag, context=context, parallel=parallel,
                               omp=omp, engine_archive=engine_archive, root=root)
    path = next(name for name in server if name.startswith("profiles/"))
    profile = Profile(Path(path), json.loads(server[path]))
    route = _qwen4_studio_route_files(profile) if studio_route else {}
    if resolve(repo, omp_tag) != (omp_commit, tag_object):
        raise Incomplete("OMP git tag changed during drafting")
    with campaign_lock(root):
        check_frozen_client(root, omp_tag, omp_commit, tag_object, assets)
        _write_qwen4_drafts(root, server, *((route,) if route else ()))
    return {"profile": path, "fingerprint": profile.fingerprint, "predecessor": original.id,
            "manifest": f"releases/{profile.id}/manifest.json",
            **({"route": next(name for name in route if name.startswith("routes/")),
                "route_manifest": f"releases/client-{profile.id.removeprefix('win11-')}/manifest.json"} if route else {})}


if __name__ == "__main__":
    raise SystemExit(main())
