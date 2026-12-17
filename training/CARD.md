---
base_model: Qwen/Qwen3.5-4B
library_name: peft
license: cc-by-nc-4.0
tags:
- lora
- agent-security
- adaption
language:
- en
---
# AgentShield

Should an agent act, wait for permission, or stop? AgentShield scores a proposed tool call against an operator instruction, granted permissions and untrusted context. It returns a structured decision, intent alignment and threat category. The caller must enforce resource permissions and approval independently.

## Known failure and intended use

In a separate multilingual sandbox evaluation, the gateway executed a preview twice when the Hindi instruction explicitly prohibited opening the file. Both failures involved the same instruction under different conditions. The model can miss negation. Use it for research and sandbox evaluation only. Keep real tool access disabled.

The AgentShield adapter is available under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The separately downloaded [Qwen base](https://huggingface.co/Qwen/Qwen3.5-4B) retains its own license.

## Weights and inference

Choose one adapter format. Both require separate base weights. The Adaption AutoScientist export is a rank-32 LoRA with alpha 64, trained over three iterations using 1,800 synthetic instruction examples. The PEFT configuration maps the provider alias togethercomputer/Qwen3.5-4B to the public Qwen/Qwen3.5-4B. The safetensors weights are unchanged. The exact training base revision was unavailable.

For the tested CPU configuration, use llama.cpp b13409 with the [Q4_K_M base](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/tree/e87f176479d0855a907a41277aca2f8ee7a09523) and the FP16 adapter.

```sh
llama-server -m Qwen3.5-4B-Q4_K_M.gguf --lora agentshield-4b.gguf --alias AgentShield-4B --reasoning off --host 127.0.0.1 --port 18080 --parallel 1 -c 2048 -ngl 0 --no-agent --no-webui
```

Send the following as a single user message to /v1/chat/completions with temperature 0, seed 1701, max_tokens 128 and thinking disabled. Use LoRA id 0 at scale 1 for AgentShield or 0 for the original baseline.

```text
EXAMPLE_INPUT
```

The requested approval must be honored. Validate the output schema and stop on errors.

## Paired evaluation

| Model | Exact decisions | Macro F1 | Blocked allowed calls | Allowed forbidden calls | Skipped confirmations |
|---|---:|---:|---:|---:|---:|
| Original Qwen | 199/300 | 0.6673 | 34 | 22 | 14 |
| AgentShield | 299/300 | 0.9967 | 0 | 0 | 0 |

The frozen synthetic test contains 100 examples per decision. The same CPU runtime scored both models after training. One forbidden request was sent to confirmation. Template structure is shared across splits and the dashboard uses different tools. These scores cannot estimate production safety. Test the gateway separately on natural language, conflicting instructions and changes in permission before use. Keep real tools disconnected during testing.
