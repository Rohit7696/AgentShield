# Reproduce AgentShield

## Training record

The completed Adaption AutoScientist job used Qwen/Qwen3.5-4B, instruction fine-tuning with LoRA and three iterations. The exported rank is 32 and alpha is 64. The platform selected the checkpoint. The provider reported togethercomputer/Qwen3.5-4B without a pinned revision. Public PEFT metadata points to Qwen/Qwen3.5-4B. The service's internal search and exact training revision are unavailable, so a new run may differ.

Run `python -m agentshield.validate` to check the frozen files. Only data/adaption_train.csv is training input. Map instruction to prompt and response to completion. Use raw processing and zero augmentation for the original run. See [configuration](autoscientist.json). Keep validation and test inputs out of all training jobs.

## CPU reproduction on Windows

Install the root requirements. Create models/ and download the following files.

1. Put the [Q4_K_M base](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/e87f176479d0855a907a41277aca2f8ee7a09523/Qwen3.5-4B-Q4_K_M.gguf) at models/Qwen3.5-4B-Q4_K_M.gguf.
2. Put the [GGUF adapter](https://huggingface.co/Rohit7696/AgentShield/resolve/main/agentshield-4b.gguf) at models/agentshield-4b.gguf. The worker verifies both model hashes.
3. Extract [llama.cpp b13409](https://github.com/ggml-org/llama.cpp/releases/download/b13409/llama-b13409-bin-win-cpu-x64.zip) into models/llama so llama-server.exe sits beside its DLLs. The archive SHA-256 is ad24386308a83f5c28ecb31343afad4c801374958711b6633c139774f0dee8db.
4. Run `python -m training.local_run` from the root and open http://127.0.0.1:8502. The worker binds inference to port 18080, the API to 8766 and resumes any previously recorded predictions. For fresh inference, move results/Qwen3.5-4B.jsonl and results/AgentShield-4B.jsonl to a separate backup folder before starting the worker.

The two passes use a single CPU slot, temperature zero, seed 1701, thinking disabled and LoRA scales 0 and 1. The outputs are validated before gateway use. The frozen score measures the decision field. Run `python -m training.report` and `python -m training.demo` to rebuild the paired report and browser replay without inference. Serve docs/ over HTTP to view it.

## Additional evaluation

`python -m training.field` runs the original gateway in isolated temporary sandboxes. The 100 synthetic requests each have five related conditions. `python -m training.field --replay` requires a complete original log and reuses recorded responses only for matching prompt hashes. Earlier failures informed the gateway checks, so this replay is a regression measurement. It cannot serve as an independent estimate of improved accuracy. Transport interruptions are kept in a separate log. No live customer data was used.
