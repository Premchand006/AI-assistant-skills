# AI-assistant-skills

**Your AI assistant writes Verilog that simulates and won't synthesise, and firmware that passes on the bench and fails in the field. These skills teach it the difference, and ship checkers that catch it when it forgets.**

[![checks](https://github.com/Premchand006/AI-assistant-skills/actions/workflows/test.yml/badge.svg)](https://github.com/Premchand006/AI-assistant-skills/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![Skills: 12](https://img.shields.io/badge/skills-12-informational.svg)
![Format: SKILL.md](https://img.shields.io/badge/format-SKILL.md-lightgrey.svg)

Twelve agent skills for RTL design, OpenLane/Sky130, Cortex-M firmware, modern
C++, ESP32 and TinyML, plus one for prose that reads like a chatbot wrote it.
They're plain `SKILL.md` folders. Install them as a Claude Code plugin, or
into Codex, Cursor, Copilot and other agents with `npx skills`.

```bash
/plugin marketplace add Premchand006/AI-assistant-skills
/plugin install silicon-skills@ai-assistant-skills      # all twelve
/plugin install rtl-verilog-lint@ai-assistant-skills    # or just one
```

**Contents:** [What it catches](#what-it-catches) ·
[Skills](#what-is-in-it) · [Install](#install) ·
[Try it in a minute](#try-it-without-installing-anything) ·
[How it is graded](#how-it-is-graded) · [Scope](#honest-scope) ·
[FAQ](#faq) · [Contributing](#contributing)

## What it catches

This UART driver compiles without a warning and works on the bench:

```c
static uint32_t rx_count;              /* shared with the ISR */
static uint8_t  rx_buf[64];

void USART1_IRQHandler(void)
{
    uint8_t byte = (uint8_t)(USART1->RDR & 0xFFU);
    printf("rx %02x\n", byte);
    rx_buf[rx_count] = byte;
    rx_count = rx_count + 1U;
}

void main_loop(void)
{
    for (;;) {
        if (rx_count > 0U) {
            rx_count--;
            process(rx_buf[rx_count]);
        }
    }
}
```

It has three bugs that won't show up on a desk. The one that ships is
`rx_count--` in `main_loop`: if the interrupt fires between its read and its
write, a byte is lost, and that might happen once a week.
`embedded-firmware-misra` teaches the assistant why, and its checker finds all
three (output trimmed):

```text
$ python3 skills/embedded-firmware-misra/scripts/check_isr_safety.py uart_driver.c

uart_driver.c:9: error: [missing-volatile] 'rx_count' is written by USART1_IRQHandler and is not volatile
uart_driver.c:17: error: [blocking-call-in-isr] printf() called in interrupt handler USART1_IRQHandler()
uart_driver.c:34: error: [unprotected-rmw] main_loop() does a read-modify-write on 'rx_count', which an interrupt also writes
    hint: volatile does not make it atomic; an interrupt between the read and the write loses an update.
          Guard it with a critical section, or use an atomic type
```

The RTL side works the same way. A two-flop synchroniser on a multi-bit bus
passes simulation and static timing, then samples values that never existed:

```text
$ python3 skills/timing-closure-cdc/scripts/cdc_scan.py cdc_mixed.sv    # trimmed

cdc_mixed.sv:36: error: [multibit-2ff] multi-bit signal 'data_fast' crosses clk_fast -> clk_slow through a two-flop synchroniser
    hint: the bits settle independently, so the destination can sample a value that never existed;
          use gray coding, a handshake, or an async FIFO
cdc_mixed.sv:36: error: [single-flop-sync] 'flag_fast' crosses clk_fast -> clk_slow through one flop
```

Both files are fixtures in this repo with planted bugs, so you can run the
same commands yourself (see [Try it](#try-it-without-installing-anything)).
Every checker is plain Python with no dependencies, and every skill ends by
listing what its checker can't see.

## What is in it

### Chip design

| Skill | For | Ships with |
|---|---|---|
| [`rtl-verilog-lint`](skills/rtl-verilog-lint/) | Synthesisable Verilog/SystemVerilog: latches, blocking assignments, reset style, multiple drivers | `check_synthesizable.py`, `lint_rtl.sh` |
| [`rtl-testbench-discipline`](skills/rtl-testbench-discipline/) | Testbenches that decide pass/fail: scoreboards, watchdogs, SVA, coverage, cocotb, UVM | `check_testbench.py` |
| [`timing-closure-cdc`](skills/timing-closure-cdc/) | STA failures and clock-domain crossings: setup vs hold, synchroniser choice, SDC | `cdc_scan.py` |
| [`openlane-sky130-flow`](skills/openlane-sky130-flow/) | RTL-to-GDSII on OpenLane 2 / Sky130: config, floorplan, congestion, sign-off | `check_config.py`, `summarize_run.py` |

### Firmware, C++ and performance

| Skill | For | Ships with |
|---|---|---|
| [`embedded-firmware-misra`](skills/embedded-firmware-misra/) | Cortex-M firmware: ISR safety, `volatile` vs atomicity, registers, stack, MISRA | `check_isr_safety.py`, `run_static.sh` |
| [`m5-onboard`](skills/m5-onboard/) | ESP32 and M5Stack boards: USB detection, bootloader download mode, firmware flashing, MicroPython | guidance for `esptool.py`, `mpremote` |
| [`cpp-coding-standards`](skills/cpp-coding-standards/) | Modern C++ (C++17/20/23): ISO Core Guidelines, RAII, Rule of Zero/Five, memory safety | `core-guidelines.md` reference |
| [`cpp-testing`](skills/cpp-testing/) | GoogleTest, GoogleMock, and CTest: test layout, fakes, fixtures, AddressSanitizer gating | `gtest-patterns.md` reference |
| [`latency-critical-systems`](skills/latency-critical-systems/) | Low-latency systems: zero-alloc hot paths, p99 profiling, cache-line alignment, lock-free queues | `latency-patterns.md` reference |

### Edge AI

| Skill | For | Ships with |
|---|---|---|
| [`onnx-quantize-tflm`](skills/onnx-quantize-tflm/) | Models onto MCUs: INT8 calibration, TFLite Micro arena, CMSIS-NN | `quantize_onnx.py`, `tflite_report.py` |

### Writing and skill authoring

| Skill | For | Ships with |
|---|---|---|
| [`humanize-writing`](skills/humanize-writing/) | Prose that reads as chatbot-written: puffed-up significance, "not X but Y", trailing -ing clauses, weasel sourcing, em dashes, bold-label bullets | `scan_ai_tells.py` |
| [`skill-eval-harness`](skills/skill-eval-harness/) | Writing and evaluating skills, including these ones | `new_skill.py` |

You don't pick a skill by hand. Once installed, the assistant loads the one
whose description matches what you asked.

<details>
<summary><b>Which skill do I need?</b> Start from the symptom.</summary>

| You are seeing | Skill |
|---|---|
| RTL passes simulation but synthesis infers a latch, or post-synthesis behaviour differs | `rtl-verilog-lint` |
| Yosys, Verilator or Verible reports an elaboration error or multiple drivers | `rtl-verilog-lint` |
| A testbench exits 0 after a failure, hangs forever, or never checks its outputs | `rtl-testbench-discipline` |
| You need SVA properties, a covergroup, a cocotb test or a UVM agent | `rtl-testbench-discipline` |
| Negative setup or hold slack, or a signal crossing between two clocks | `timing-closure-cdc` |
| Writing or fixing an SDC file; intermittent hardware failures simulation cannot reproduce | `timing-closure-cdc` |
| An OpenLane 2 run fails on congestion, antenna, DRC, LVS or timing | `openlane-sky130-flow` |
| Writing a `config.json` for a Sky130 or GF180MCU tapeout | `openlane-sky130-flow` |
| A Cortex-M or STM32 device works on the bench and fails intermittently in the field | `embedded-firmware-misra` |
| Reviewing an ISR, a ring buffer, a register header, or FreeRTOS/Zephyr task code | `embedded-firmware-misra` |
| An ESP32 or M5Stack board will not enter download mode, or `esptool` flashing fails | `m5-onboard` |
| Reviewing C++ for ownership, RAII, `const`-correctness or undefined behaviour | `cpp-coding-standards` |
| GoogleTest/CTest setup, flaky tests, or ASan/UBSan/TSan in a C++ test suite | `cpp-testing` |
| p99 latency spikes, jitter, false sharing, or heap allocation on a hot path | `latency-critical-systems` |
| Accuracy drops after INT8 quantisation, or a TFLite Micro arena fails to allocate | `onnx-quantize-tflm` |
| A README, post or doc sounds robotic, generic or like ChatGPT wrote it | `humanize-writing` |
| Writing a new skill, or a skill that does not trigger or does not help | `skill-eval-harness` |

</details>

## Install

| You want | Run |
|---|---|
| One skill in Claude Code | `/plugin install rtl-verilog-lint@ai-assistant-skills` |
| All twelve skills in Claude Code | `/plugin install silicon-skills@ai-assistant-skills` |
| One skill in any agent (Codex, Cursor, Copilot and others) | `npx skills add Premchand006/AI-assistant-skills --skill rtl-verilog-lint` |
| A skill your whole team gets from the repo | copy it into `.claude/skills/` and commit it |

**Claude Code plugin.** Add the marketplace once with
`/plugin marketplace add Premchand006/AI-assistant-skills`, then install by
name. Each skill is its own plugin, and `silicon-skills` is all of them in
one. Pick one style, not both, or each skill loads twice. `/plugin` browses
everything the marketplace lists, and
`/plugin marketplace update ai-assistant-skills` pulls new versions.

**`npx skills`, for any agent.** The [skills CLI](https://github.com/vercel-labs/skills)
reads the standard `skills/<name>/SKILL.md` layout and installs into whichever
agents you have. It needs Node.js 22.20 or later.

```bash
npx skills add Premchand006/AI-assistant-skills --list                         # see what is here
npx skills add Premchand006/AI-assistant-skills --skill rtl-verilog-lint       # into this project
npx skills add Premchand006/AI-assistant-skills --skill '*' -g -a claude-code  # all, every project
```

**By hand.** Each skill is a self-contained folder, and where you put it
decides who gets it. `~/.claude/skills/<name>/` is just you, in every project.
`.claude/skills/<name>/` inside a repository is everyone who clones it, once
you commit it.

```bash
git clone --depth 1 https://github.com/Premchand006/AI-assistant-skills
cp -r AI-assistant-skills/skills/rtl-verilog-lint ~/.claude/skills/          # personal
cp -r AI-assistant-skills/skills/rtl-verilog-lint your-repo/.claude/skills/  # team
```

On Windows PowerShell:
`Copy-Item -Recurse AI-assistant-skills\skills\rtl-verilog-lint $HOME\.claude\skills\`

For a chip or firmware repo, the project folder is usually the better choice.
The skill travels with the code it's about, and a new teammate's assistant has
it from their first clone. The `evals/` folder inside each skill is only for
this repo's harness, so you can leave it out.

## Try it without installing anything

The checkers run on their own against the fixtures in this repo. You need
Python 3.10 or later and nothing else: no EDA tools, no ML libraries.

```bash
git clone https://github.com/Premchand006/AI-assistant-skills
cd AI-assistant-skills

# RTL that simulates but will not synthesise (10 findings)
python3 skills/rtl-verilog-lint/scripts/check_synthesizable.py \
        evals/fixtures/rtl/bad_fifo.sv --fail-on never

# A clock-domain crossing that RTL simulation and STA both miss
python3 skills/timing-closure-cdc/scripts/cdc_scan.py \
        evals/fixtures/rtl/cdc_mixed.sv --fail-on never

# Firmware that works on the bench and fails in the field
python3 skills/embedded-firmware-misra/scripts/check_isr_safety.py \
        evals/fixtures/firmware/uart_driver.c --fail-on never

# A paragraph that reads like a chatbot wrote it
python3 skills/humanize-writing/scripts/scan_ai_tells.py \
        evals/fixtures/prose/ai_draft.md --fail-on never
```

On Windows use `python` in place of `python3`. The two wrapper scripts
(`lint_rtl.sh`, `run_static.sh`) also call Verilator, Yosys, Verible and
cppcheck when they're installed, and say which ones they skipped. Every
checker takes `--json` for tools and `--fail-on error|warn|info|never` for CI
and pre-commit hooks.

## How it is graded

Most skill collections tell you a skill helps. This one ships the tests that
would show it doesn't. Each skill has three kinds of eval, described in full
in [docs/eval-methodology.md](docs/eval-methodology.md).

Usefulness runs the same prompt with the skill and without it, graded by the
same deterministic checks. The cases come from mistakes models actually make,
because a case both runs pass measures nothing. Discovery gives the model only
the descriptions of all twelve skills and checks that a prompt meant for this
one selects it. Adversarial discovery sends prompts that share vocabulary with
the skill but belong elsewhere, which measures false triggers and the context
bloat they cause.

<!-- EVAL-RESULTS:START -->
| Skill | Cases | Passed with skill | Passed without | Discovery hit | Adversarial clean |
|---|---|---|---|---|---|
| `cpp-coding-standards` | 2 | 2/2 | 2/2 | 6/6 | 5/5 |
| `cpp-testing` | 2 | 2/2 | 2/2 | 5/5 | 4/4 |
| `embedded-firmware-misra` | 5 | 5/5 | 5/5 | 6/6 | 6/6 |
| `humanize-writing` | 4 | 2/4 | 0/4 | 6/6 | 5/5 |
| `latency-critical-systems` | 2 | 2/2 | 2/2 | 4/4 | 4/4 |
| `m5-onboard` | 2 | 2/2 | 2/2 | 4/4 | 4/4 |
| `onnx-quantize-tflm` | 5 | 5/5 | 5/5 | 6/6 | 6/6 |
| `openlane-sky130-flow` | 5 | 5/5 | 2/5 | 5/5 | 6/6 |
| `rtl-testbench-discipline` | 5 | 5/5 | 4/5 | 6/6 | 6/6 |
| `rtl-verilog-lint` | 5 | 5/5 | 2/5 | 5/5 | 6/6 |
| `skill-eval-harness` | 5 | 5/5 | 3/5 | 6/6 | 6/6 |
| `timing-closure-cdc` | 5 | 4/5 | 4/5 | 6/6 | 6/6 |

_runner: replay · model: claude-sonnet-5 · 2026-12-13 12:25 UTC_
<!-- EVAL-RESULTS:END -->

47 usefulness cases, 65 discovery prompts and 64 adversarial prompts, all
recorded with `claude-sonnet-5` on 2026-12-13. With its skill the model passed
44 of 47 usefulness cases; without it, 33. Discovery picked the right skill for
65 of 65 prompts and stayed quiet on 64 of 64 that belonged elsewhere.

Read the table per skill, not as a total. Where both columns are full (C++,
firmware, latency, ESP32 and quantisation), the cases don't separate skill
from baseline yet and need harder prompts. The gains are in RTL design and
testbenches, OpenLane, skill authoring and writing. Three cases still fail with the skill, and they stay in the table:
`sdc-async-clocks` (the model prefers `set_clock_groups` over the
`set_max_delay -datapath_only` the case expects), and two `humanize-writing`
cases, one of which invents a citation the skill says not to invent.

Each call ran with no tools, no installed skills or settings, and an empty
working folder, so the only difference between the columns is the `SKILL.md`
text. Missing transcripts are never counted as passes. To re-grade or
re-record:

```bash
pip install -r requirements-dev.txt
python3 evals/eval_runner.py --runner cli --record   # calls `claude -p` per case
python3 evals/eval_runner.py --runner replay         # re-grade, no API key
```

Recorded transcripts are committed, so anyone can re-grade them, disagree with
a grader, and show their working. A live run sends each prompt, its fixtures
and (with the skill on) the full `SKILL.md` to the model provider, so use only
material you're allowed to share. Responses are scanned for credentials and
personal data before they're written; see [SECURITY.md](SECURITY.md).

### What CI checks on every push

```bash
python3 tools/validate_skills.py --strict   # 12/12 skills pass
python3 tools/test_scripts.py               # 10/10 script checks pass
python3 tools/test_eval_runner.py           # eval harness failure semantics
python3 tools/check_transcripts.py          # no secrets in committed transcripts
python3 tools/smoke_imports.py              # 18 scripts compile; ONNX path runs
python3 tools/check_docs_sync.py            # README, llms.txt, manifests match the repo
```

`make check` runs all of them, on a fresh clone with
`pip install -r requirements-dev.txt`, across Python 3.10, 3.12 and 3.13.

| Claim | Evidence |
|---|---|
| Every skill meets the frontmatter and size budgets | `tools/validate_skills.py --strict`, in CI |
| Every checker finds the planted defects and stays quiet on clean fixtures | `tools/test_scripts.py`, 10 cases, in CI |
| The ONNX quantisation path runs end to end and reports accuracy | `tools/smoke_imports.py`, against `evals/fixtures/edge/` |
| A runner error, timeout or missing transcript is never graded as a model answer | `tools/test_eval_runner.py`, in CI |
| The counts and skill lists in this README are current | `tools/check_docs_sync.py`, in CI |
| Every skill installs as its own Claude Code plugin | `tools/check_docs_sync.py` checks a marketplace entry exists per skill |
| Skills change model output on the cases written for them | 44/47 with skill vs 33/47 without, recorded transcripts in `evals/transcripts/`, re-graded in CI |
| `tflite_report.py` produces a correct report | **not covered**; needs a real `.tflite` and an interpreter, so only its dependency handling is tested |

## Honest scope

The domain is digital design, silicon implementation on the open flow,
Cortex-M class firmware, ESP32 provisioning, modern C++ and its tests, latency
engineering, and model deployment to MCUs. Not analog, RF, Linux drivers or
server-side inference. `humanize-writing` is the one skill outside hardware,
here because the READMEs and docs for these projects get drafted with an
assistant too.

The checkers are heuristics. They read text with regular expressions after
stripping comments. They don't elaborate designs, expand macros or preprocess
C, so they miss defects inside macros and across module or translation-unit
boundaries. Verilator, Yosys, cppcheck, a real CDC tool and synthesis remain
the authorities. A clean run means the installed checks found nothing, and the
wrapper scripts print which tools were missing, because skipped is not passed.

Some skills are thinner than the rest. `cpp-coding-standards`, `cpp-testing`,
`latency-critical-systems` and `m5-onboard` ship reference material rather
than checkers, and have two usefulness cases each where the others have five.

The set stays small on purpose. Breadth is where skill quality goes to die and
where context bloat starts, so a skill that fails its own evals gets fixed or
removed rather than shipped.

## FAQ

**Does this only work with Claude?**
No. The format is the open `SKILL.md` layout: YAML frontmatter with `name` and
`description`, a Markdown body, and optional `scripts/` and `references/`. The
Claude Code plugin is one way to install it, and `npx skills` covers most
other agents. The evals call `claude -p` by default, but the graders only read
text.

**Do the checkers replace Verilator, Yosys or cppcheck?**
No. They catch the specific patterns the skills teach, with no dependencies,
so an assistant can run them anywhere. The wrapper scripts call the real tools
when they're installed.

**Can I use one skill without the others?**
Yes. Each folder is self-contained and each is its own plugin. Descriptions
name their neighbours ("not for testbench structure, which belongs to
`rtl-testbench-discipline`") so installing several doesn't make them fight
over the same prompt.

**Can I trust the eval numbers?**
Check them. Every transcript is committed, `--runner replay` re-grades them
with no API key, and CI does exactly that on every push. The cases are
deliberately ones a model tends to get wrong, so the numbers are a floor on a
hard sample, not a success rate. If you think a grader is wrong, open an issue
with the transcript.

**How do I write a skill that meets this bar?**
Start with `skill-eval-harness`, then read
[docs/authoring-skills.md](docs/authoring-skills.md).

## Contributing

The most useful contribution is a real bug. If a checker missed something an
assistant wrote for you, or flagged something correct, open an issue with a
minimal snippet. It becomes a fixture, and the fixture keeps the checker
honest from then on.

New skills are welcome in these domains, with an eval suite. A pull request
has to pass `tools/validate_skills.py --strict`, include usefulness cases the
baseline plausibly fails and adversarial discovery prompts, and end with an
honest-limits section. See [CONTRIBUTING.md](CONTRIBUTING.md).

```bash
python3 skills/skill-eval-harness/scripts/new_skill.py my-skill-name
```

If one of these saved you a debugging session, a star helps other hardware and
firmware developers find it.

## License

MIT. Every skill here is written for this repository; no `SKILL.md` text is
copied from another project.
