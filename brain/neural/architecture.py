from dataclasses import dataclass, asdict

@dataclass(frozen=True)
class DecoderConfig:
    vocab_size: int = 16384
    hidden_size: int = 768
    layers: int = 12
    attention_heads: int = 12
    ffn_size: int = 3072
    max_sequence_length: int = 1024
    tie_embeddings: bool = True

    def validate(self):
        if self.hidden_size % self.attention_heads:
            raise ValueError("hidden_size_must_be_divisible_by_attention_heads")
        for key, value in asdict(self).items():
            if key != "tie_embeddings" and (not isinstance(value, int) or value <= 0):
                raise ValueError("invalid_architecture_value_" + key)

    def parameter_count(self):
        self.validate()
        d, v, f, n, seq = self.hidden_size, self.vocab_size, self.ffn_size, self.layers, self.max_sequence_length
        # Q/K/V/O projections + two-layer FFN + two RMSNorm vectors per block.
        block = n * (4*d*d + 2*d*f + 2*d)
        embeddings = v*d
        output = 0 if self.tie_embeddings else v*d
        positions = seq*d
        return block + embeddings + output + positions + d

    def report(self):
        count = self.parameter_count()
        return {
            "architecture": "EVOLVE Decoder-only Transformer",
            "config": asdict(self),
            "estimated_parameters": count,
            "target_parameters": 100000000,
            "target_delta": 100000000-count,
            "weights_allocated": False,
            "weights_trained": False,
            "note": "این مشخصات معماری است؛ وزن‌ها هنوز ساخته یا آموزش داده نشده‌اند."
        }
