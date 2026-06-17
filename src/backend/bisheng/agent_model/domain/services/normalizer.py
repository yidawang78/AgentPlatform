"""能力向量归一化引擎

将异构能力向量归一化到 [0,1] 区间，提供相似度计算与最佳匹配搜索。
不同维度类型（float/int/enum/bool/list）采用不同的归一化策略。
"""

import math
from collections.abc import Sequence

from ..models.capability import CapabilityVector, NormalizedCapabilityVector
from ..models.dimension import DIMENSION_DEFINITIONS, CapabilityDimensionDef, DimensionType
from ..models.agent_type import AgentCategory


def _get_dim_def(name: str) -> CapabilityDimensionDef | None:
    for d in DIMENSION_DEFINITIONS:
        if d.name == name:
            return d
    return None


def _norm_float(raw: float, defn: CapabilityDimensionDef) -> float:
    """连续值: (x - min) / (max - min)"""
    denom = defn.range_max - defn.range_min
    if denom == 0:
        return 0.5
    return max(0.0, min(1.0, (raw - defn.range_min) / denom))


def _norm_int(raw: int, defn: CapabilityDimensionDef) -> float:
    return _norm_float(float(raw), defn)


def _norm_enum(raw: str, defn: CapabilityDimensionDef) -> float:
    """枚举值: 按顺序均匀映射到 [0, 1]"""
    if not defn.enum_values:
        return 0.5
    try:
        idx = defn.enum_values.index(raw)
    except ValueError:
        return 0.5
    if len(defn.enum_values) <= 1:
        return 0.5
    return idx / (len(defn.enum_values) - 1)


def _norm_bool(raw: bool, _defn: CapabilityDimensionDef) -> float:
    return 1.0 if raw else 0.0


def _norm_list(raw: list, defn: CapabilityDimensionDef) -> float:
    """列表值: 按包容度评分 — 对预定义集合的覆盖率"""
    if not isinstance(raw, list) or not raw:
        return 0.0
    if defn.name == "sensing_types":
        from ..models.agent_type import SensingType
        valid = {s.value for s in SensingType}
    elif defn.name == "connectivity":
        from ..models.agent_type import ConnectivityType
        valid = {c.value for c in ConnectivityType}
    else:
        valid = set(raw)
    hits = sum(1 for v in raw if v in valid)
    return min(1.0, hits / max(len(valid), 1))


NORM_DISPATCH = {
    DimensionType.FLOAT: _norm_float,
    DimensionType.INT: _norm_int,
    DimensionType.ENUM: _norm_enum,
    DimensionType.BOOL: _norm_bool,
    DimensionType.LIST: _norm_list,
}


def normalize(vector: CapabilityVector) -> NormalizedCapabilityVector:
    """将所有维度归一化到 [0, 1] 区间"""
    normalized: dict[str, float] = {}
    for name in vector.model_fields:
        defn = _get_dim_def(name)
        if defn is None:
            continue
        raw = getattr(vector, name)
        norm_fn = NORM_DISPATCH.get(defn.dim_type, _norm_float)
        normalized[name] = norm_fn(raw, defn)
    return NormalizedCapabilityVector(
        agent_id="",
        agent_type=AgentCategory.SENSOR,
        original=vector,
        normalized=normalized,
    )


def normalize_with_id(agent_id: str, agent_type: AgentCategory,
                      vector: CapabilityVector) -> NormalizedCapabilityVector:
    result = normalize(vector)
    result.agent_id = agent_id
    result.agent_type = agent_type
    return result


def _get_weight(name: str) -> float:
    defn = _get_dim_def(name)
    return defn.weight if defn else 1.0


def _vector_to_array(norm: NormalizedCapabilityVector, dim_names: list[str]) -> list[float]:
    return [norm.normalized.get(n, 0.0) for n in dim_names]


def cosine_similarity(a: NormalizedCapabilityVector, b: NormalizedCapabilityVector) -> float:
    """余弦相似度"""
    dim_names = sorted(set(a.keys()) & set(b.keys()))
    if not dim_names:
        return 0.0
    va = _vector_to_array(a, dim_names)
    vb = _vector_to_array(b, dim_names)
    dot = sum(x * y for x, y in zip(va, vb))
    mag_a = math.sqrt(sum(x * x for x in va))
    mag_b = math.sqrt(sum(x * x for x in vb))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


def euclidean_distance(a: NormalizedCapabilityVector, b: NormalizedCapabilityVector) -> float:
    """欧几里得距离（归一化后 ∈ [0, √D]）"""
    dim_names = sorted(set(a.keys()) & set(b.keys()))
    if not dim_names:
        return float("inf")
    va = _vector_to_array(a, dim_names)
    vb = _vector_to_array(b, dim_names)
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(va, vb)))


def weighted_match(a: NormalizedCapabilityVector, b: NormalizedCapabilityVector,
                   weights: dict[str, float] | None = None) -> float:
    """加权匹配得分: Σ(w_i * (1 - |a_i - b_i|)) / Σw_i"""
    dim_names = sorted(set(a.keys()) & set(b.keys()))
    if not dim_names:
        return 0.0
    total_weight = 0.0
    score = 0.0
    for name in dim_names:
        w = weights.get(name, _get_weight(name)) if weights else _get_weight(name)
        diff = 1.0 - abs(a.normalized.get(name, 0.0) - b.normalized.get(name, 0.0))
        score += w * diff
        total_weight += w
    return score / total_weight if total_weight > 0 else 0.0


def find_best_match(
    target: NormalizedCapabilityVector,
    candidates: Sequence[NormalizedCapabilityVector],
    top_k: int = 5,
    weights: dict[str, float] | None = None,
) -> list[tuple[str, float]]:
    """从候选集中找到最佳匹配，返回 [(agent_id, score), ...]"""
    scored: list[tuple[str, float]] = []
    for c in candidates:
        score = weighted_match(target, c, weights)
        scored.append((c.agent_id, score))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:top_k]
