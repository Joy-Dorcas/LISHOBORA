"""Language model backends. The default is none: the service then answers with
knowledge base text only. The hf backend loads a local model (and an optional
LoRA adapter) with transformers. It is never required for safe operation."""
import logging
import os

log = logging.getLogger("lishobora")


class NullBackend:
    available = False
    name = "none"

    def generate(self, messages):
        return None


class HFBackend:
    name = "hf"

    def __init__(self, model_path, adapter_path=None):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path, torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32)
        if adapter_path:
            from peft import PeftModel
            self.model = PeftModel.from_pretrained(self.model, adapter_path)
        if torch.cuda.is_available():
            self.model.to("cuda")
        self.model.eval()
        self.available = True

    def generate(self, messages, max_new_tokens=220):
        try:
            import torch
            ids = self.tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt")
            ids = ids.to(self.model.device)
            with torch.no_grad():
                out = self.model.generate(ids, max_new_tokens=max_new_tokens, do_sample=False)
            return self.tok.decode(out[0][ids.shape[1]:], skip_special_tokens=True).strip()
        except Exception as exc:  # never let the model break the safety path
            log.warning("llm_generate_failed %s", type(exc).__name__)
            return None


def get_backend():
    kind = os.environ.get("LLM_BACKEND", "none").lower()
    if kind == "hf":
        try:
            return HFBackend(os.environ["LLM_MODEL_PATH"], os.environ.get("LLM_ADAPTER_PATH") or None)
        except Exception as exc:
            log.error("llm_backend_load_failed %s: falling back to none", type(exc).__name__)
    return NullBackend()
