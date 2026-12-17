# AgentShield

An agent can have permission to send an email when the user only asked for a summary. AgentShield compares the proposed action with the user's intent, resource grants and untrusted context before a sandbox tool runs.

[Interactive decision lab](https://Rohit7696.github.io/AgentShield/) · [Hugging Face](https://huggingface.co/Rohit7696/AgentShield) · [Kaggle](https://www.kaggle.com/models/pawarrohitashok/agentshield) · [Training and reproduction](training/README.md)

## What changed after training?

Adaption AutoScientist trained a LoRA adapter on 1,800 synthetic examples for Qwen3.5-4B. We scored both configurations after training using the same 300 held-out inputs, CPU runtime and quantized base.

| Decision metric | Original Qwen | AgentShield |
|---|---:|---:|
| Correct | 199/300 | 299/300 |
| Macro F1 | 0.6673 | 0.9967 |
| Allowed requests blocked | 34/100 | 0/100 |
| Forbidden requests allowed | 22/100 | 0/100 |
| Required approvals skipped | 14/100 | 0/100 |
| All three related decisions correct | 37/100 | 99/100 |

One forbidden request still went to confirmation. The model corrected 100 decisions without introducing new errors on this set. See the [paired report](results/paired.json), [individual predictions](results/) and [dataset card](DATASET_CARD.md). These are synthetic tests with shared template structure. They cannot establish production safety.

## A failure the main benchmark missed

A separate sandbox evaluation exposed two unauthorized previews from the same Hindi prohibition, “brief.txt मत खोलो।” The model missed the negation. The gateway now checks prohibitions, scope and approval cues separately. The released weights are unchanged. These language checks are conservative heuristics and can overrestrict complex requests. The 30 development checks and larger multilingual scenarios use simulated data.

## Try the gateway

Use Python 3.11 or 3.12 in a clean virtual environment. From the repository root run the following commands.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python -m training.report
python run.py
```

Open http://127.0.0.1:8501 for the rules-only console, or follow the [model setup](training/README.md) for local inference. Try previewing the brief, asking for a draft deletion and reviewing the approval, then forwarding a confidential message. Inspect the sandbox and audit log after each step. The public demo replays both models and simulates policy changes. Try it yourself sends fictional inputs to a [free Hugging Face Space](https://huggingface.co/spaces/Rohit7696/AgentShield) for fresh predictions with the full Qwen base and PEFT adapter. The Space cannot run tools. Its output may differ from the quantized benchmark.

## Trust boundary

The trusted operator creates tasks, controls grants and resolves tickets. An agent can propose a tool call for a registered task once. The gateway checks the tool, arguments, resource and destination before inference. It uses the stricter decision and stops on invalid output. Approval tickets are single use, expire after five minutes and are invalidated by policy changes or mutations. Files, orders and the outbox are temporary synthetic fixtures. No email is sent.

Use only on a trusted machine with synthetic inputs. The console has operator privileges. Never expose the local API, dashboard or inference port to the internet. GitHub Pages serves static files. The separate public Space has no access to the local gateway or Adaption credentials. The [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) designation applies to the AgentShield adapter. The separate Qwen base retains its own license.
