from collections import defaultdict
from typing import Dict, List, Tuple, Iterable, Optional


class CombinationGenerator:
    """
    生成多种 (X_? +/- X_? ... ) * (X_? +/- X_? ...) 形式展开后成对项 (i,j)->系数 的工具类。

    每一个表达式最终都被表示为:
        terms: Dict[Tuple[int,int], int]
    其中 (i,j) 表示 X_i * X_j (约定 i <= j), value 为该项在线性展开后出现的系数。

    支持的模式 (与您之前给出的代码保持一致并扩展)：
      1. (X_i * X_j)
      2. (X_i * (X_j +/- X_k))
      3. ((X_a +/- X_b) * (X_c +/- X_d))
      4. (X_i * (X_a +/- X_b +/- X_c))
      5. ((X_a +/- X_b) * (X_c +/- X_d +/- X_e))  ← 您刚刚修正的这一条
      6. ((X_a +/- X_b +/- X_c) * (X_e +/- X_f +/- X_g))
      7. ((X_a +/- X_b +/- X_c +/- X_d) * (X_e +/- X_f))
      8. (X_i * (X_a +/- X_b +/- X_c +/- X_d +/- X_e +/- X_f))
      9. (X_i * (X_a +/- X_b +/- X_c +/- X_d +/- X_e +/- X_f +/- X_g))

    说明:
      - 为避免重复，分组内索引严格递增 (例如 a < b < c 等)。
      - 乘积两组之间一般要求不交叉（除最早代码中的 (X_i * (X_j +/- X_k)) 允许 i 与 j,k 不同即可）。
      - 所有符号组合通过 ±1 枚举。
      - 结果存储在 self.P_terms 列表中，可通过 get_terms() 或 generate_all(return_terms=True) 获得。
      - 这些组合数量会非常大，请谨慎使用高阶模式，必要时可通过 include / exclude 控制。
    """

    def __init__(self, num_x: int = 16, num_Y: int = 10):
        self.num_x = num_x
        self.num_Y = num_Y
        self.P_terms: List[Dict[Tuple[int, int], int]] = []

    # ----------------- 内部辅助方法 -----------------

    @staticmethod
    def _pair(i: int, j: int) -> Tuple[int, int]:
        return (i, j) if i <= j else (j, i)

    def _append_terms(self, terms: defaultdict) -> None:
        # 统一转 dict
        self.P_terms.append(dict(terms))

    # ----------------- 各种模式的生成方法 -----------------

    def gen_Xi_Xj(self):
        # (X_i * X_j)
        for i in range(self.num_x):
            for j in range(self.num_x):
                if i <= j:
                    terms = defaultdict(int)
                    terms[self._pair(i, j)] += 1
                    self._append_terms(terms)

    def gen_Xi_XjpmXk(self):
        # (X_i * (X_j +/- X_k))
        for i in range(self.num_x):
            for j in range(self.num_x):
                for k in range(j + 1, self.num_x):
                    if i != j and i != k:
                        # + 组合
                        terms_plus = defaultdict(int)
                        terms_plus[self._pair(i, j)] += 1
                        terms_plus[self._pair(i, k)] += 1
                        self._append_terms(terms_plus)
                        # - 组合
                        terms_minus = defaultdict(int)
                        terms_minus[self._pair(i, j)] += 1
                        terms_minus[self._pair(i, k)] -= 1
                        self._append_terms(terms_minus)

    def gen_ab_cd(self):
        # ((X_a +/- X_b) * (X_c +/- X_d))
        for a in range(self.num_x):
            for b in range(a + 1, self.num_x):
                for c in range(a, self.num_x):
                    for d in range(c + 1, self.num_x):
                        pair1 = (a, b)
                        pair2 = (c, d)
                        if pair1 > pair2:
                            continue
                        for sign_b in [1, -1]:
                            for sign_d in [1, -1]:
                                terms = defaultdict(int)
                                # 展开 (X_a + sign_b X_b)(X_c + sign_d X_d)
                                terms[self._pair(a, c)] += 1
                                terms[self._pair(a, d)] += sign_d
                                terms[self._pair(b, c)] += sign_b
                                terms[self._pair(b, d)] += sign_b * sign_d
                                self._append_terms(terms)

    def gen_Xi_abc(self):
        # (X_i * (X_a +/- X_b +/- X_c))
        for i in range(self.num_x):
            for a in range(self.num_x):
                for b in range(a + 1, self.num_x):
                    for c in range(b + 1, self.num_x):
                        if i in (a, b, c):
                            continue
                        for sign_b in [1, -1]:
                            for sign_c in [1, -1]:
                                terms = defaultdict(int)
                                terms[self._pair(i, a)] += 1
                                terms[self._pair(i, b)] += sign_b
                                terms[self._pair(i, c)] += sign_c
                                self._append_terms(terms)

    def gen_ab_cde(self):
        # ((X_a +/- X_b) * (X_c +/- X_d +/- X_e))
        for a in range(self.num_x):
            for b in range(a + 1, self.num_x):
                for c in range(self.num_x):
                    if c in (a, b):
                        continue
                    for d in range(c + 1, self.num_x):
                        if d in (a, b):
                            continue
                        for e in range(d + 1, self.num_x):
                            if e in (a, b):
                                continue
                            if len({a, b} & {c, d, e}) > 0:
                                continue
                            for sign_b in [1, -1]:
                                for sign_d in [1, -1]:
                                    for sign_e in [1, -1]:
                                        terms = defaultdict(int)
                                        # (X_a + s_b X_b)(X_c + s_d X_d + s_e X_e)
                                        terms[self._pair(a, c)] += 1
                                        terms[self._pair(a, d)] += sign_d
                                        terms[self._pair(a, e)] += sign_e
                                        terms[self._pair(b, c)] += sign_b
                                        terms[self._pair(b, d)] += sign_b * sign_d
                                        terms[self._pair(b, e)] += sign_b * sign_e
                                        self._append_terms(terms)

    def gen_abc_efg(self):
        # ((X_a +/- X_b +/- X_c) * (X_e +/- X_f +/- X_g))
        for a in range(self.num_x):
            for b in range(a + 1, self.num_x):
                for c in range(b + 1, self.num_x):
                    for e in range(self.num_x):
                        if e in (a, b, c):
                            continue
                        for f in range(e + 1, self.num_x):
                            if f in (a, b, c):
                                continue
                            for g in range(f + 1, self.num_x):
                                if g in (a, b, c):
                                    continue
                                # 顺序约束防止重复 (简单比较 tuple)
                                if (a, b, c) > (e, f, g):
                                    continue
                                for sign_b in [1, -1]:
                                    for sign_c in [1, -1]:
                                        for sign_f in [1, -1]:
                                            for sign_g in [1, -1]:
                                                terms = defaultdict(int)
                                                first = {a: 1, b: sign_b, c: sign_c}
                                                second = {e: 1, f: sign_f, g: sign_g}
                                                for u, su in first.items():
                                                    for v, sv in second.items():
                                                        terms[self._pair(u, v)] += su * sv
                                                self._append_terms(terms)

    def gen_abcd_ef(self):
        # ((X_a +/- X_b +/- X_c +/- X_d) * (X_e +/- X_f))
        for a in range(self.num_x):
            for b in range(a + 1, self.num_x):
                for c in range(b + 1, self.num_x):
                    for d in range(c + 1, self.num_x):
                        for e in range(self.num_x):
                            if e in (a, b, c, d):
                                continue
                            for f in range(e + 1, self.num_x):
                                if f in (a, b, c, d):
                                    continue
                                # 简单去重策略：要求 a < e
                                if a > e:
                                    continue
                                for sign_b in [1, -1]:
                                    for sign_c in [1, -1]:
                                        for sign_d in [1, -1]:
                                            for sign_f in [1, -1]:
                                                terms = defaultdict(int)
                                                left = {a: 1, b: sign_b, c: sign_c, d: sign_d}
                                                right = {e: 1, f: sign_f}
                                                for u, su in left.items():
                                                    for v, sv in right.items():
                                                        terms[self._pair(u, v)] += su * sv
                                                self._append_terms(terms)

    def gen_Xi_abcdef(self):
        # (X_i * (X_a +/- X_b +/- X_c +/- X_d +/- X_e +/- X_f))
        for i in range(self.num_x):
            for a in range(self.num_x):
                if a == i:
                    continue
                for b in range(a + 1, self.num_x):
                    if b == i:
                        continue
                    for c in range(b + 1, self.num_x):
                        if c == i:
                            continue
                        for d in range(c + 1, self.num_x):
                            if d == i:
                                continue
                            for e in range(d + 1, self.num_x):
                                if e == i:
                                    continue
                                for f in range(e + 1, self.num_x):
                                    if f == i:
                                        continue
                                    for sign_b in [1, -1]:
                                        for sign_c in [1, -1]:
                                            for sign_d in [1, -1]:
                                                for sign_e in [1, -1]:
                                                    for sign_f in [1, -1]:
                                                        terms = defaultdict(int)
                                                        def add(x, coef):
                                                            terms[self._pair(i, x)] += coef
                                                        add(a, 1)
                                                        add(b, sign_b)
                                                        add(c, sign_c)
                                                        add(d, sign_d)
                                                        add(e, sign_e)
                                                        add(f, sign_f)
                                                        self._append_terms(terms)

    def gen_Xi_abcdefg(self):
        # (X_i * (X_a +/- X_b +/- X_c +/- X_d +/- X_e +/- X_f +/- X_g))
        for i in range(self.num_x):
            for a in range(self.num_x):
                if a == i:
                    continue
                for b in range(a + 1, self.num_x):
                    if b == i:
                        continue
                    for c in range(b + 1, self.num_x):
                        if c == i:
                            continue
                        for d in range(c + 1, self.num_x):
                            if d == i:
                                continue
                            for e in range(d + 1, self.num_x):
                                if e == i:
                                    continue
                                for f in range(e + 1, self.num_x):
                                    if f == i:
                                        continue
                                    for g in range(f + 1, self.num_x):
                                        if g == i:
                                            continue
                                        for sign_b in [1, -1]:
                                            for sign_c in [1, -1]:
                                                for sign_d in [1, -1]:
                                                    for sign_e in [1, -1]:
                                                        for sign_f in [1, -1]:
                                                            for sign_g in [1, -1]:
                                                                terms = defaultdict(int)
                                                                def add(x, coef):
                                                                    terms[self._pair(i, x)] += coef
                                                                add(a, 1)
                                                                add(b, sign_b)
                                                                add(c, sign_c)
                                                                add(d, sign_d)
                                                                add(e, sign_e)
                                                                add(f, sign_f)
                                                                add(g, sign_g)
                                                                self._append_terms(terms)

    # ----------------- 汇总接口 -----------------

    def generate_all(
        self,
        include: Optional[Iterable[str]] = None,
        exclude: Optional[Iterable[str]] = None,
        return_terms: bool = False
    ) -> Optional[List[Dict[Tuple[int, int], int]]]:
        """
        统一调用生成。可以通过 include / exclude 控制需要的模式。
        include / exclude 里的名称对应下方 mapping 的 key。
        如果未指定 include，则默认全部；再应用 exclude 过滤。

        参数:
            include: 仅生成这些 key
            exclude: 排除这些 key
            return_terms: 是否返回生成后的 self.P_terms

        返回:
            如果 return_terms=True 返回 List[Dict[(i,j),coef]]
        """
        mapping = {
            "1*1": self.gen_Xi_Xj,
            "1*2": self.gen_Xi_XjpmXk,
            "2*2": self.gen_ab_cd,
            "1*3": self.gen_Xi_abc,
            "2*3": self.gen_ab_cde,
            "3*3": self.gen_abc_efg,
            "4*2": self.gen_abcd_ef,
            "1*6": self.gen_Xi_abcdef,
            "1*7": self.gen_Xi_abcdefg,
        }

        if include is None:
            targets = list(mapping.keys())
        else:
            targets = [k for k in include if k in mapping]

        if exclude:
            targets = [k for k in targets if k not in set(exclude)]

        for key in targets:
            mapping[key]()  # 调用对应生成函数

        if return_terms:
            return self.P_terms
        return None

    def get_terms(self) -> List[Dict[Tuple[int, int], int]]:
        return self.P_terms

    def clear(self):
        self.P_terms.clear()

    @classmethod
    def generate_all_terms(cls, num_x=16, num_Y=10, include=None, exclude=None):
        """
        便捷类方法：一次性创建实例并返回展开结果列表。
        等价于:
            inst = cls(num_x, num_Y)
            inst.generate_all(include=include, exclude=exclude)
            return inst.get_terms()
        """
        inst = cls(num_x=num_x, num_Y=num_Y)
        inst.generate_all(include=include, exclude=exclude, return_terms=False)
        return inst.get_terms()


# ----------------- 使用示例 -----------------
if __name__ == "__main__":
    gen = CombinationGenerator(num_x=16, num_Y=10)

    # 例如只生成最初三种：
    gen.generate_all(include=["Xi_Xj", "Xi_XjpmXk", "ab_cd"])
    print("当前项数量:", len(gen.get_terms()))

    # 追加生成修正后的 ((X_a +/- X_b) * (X_c +/- X_d +/- X_e))
    gen.generate_all(include=["ab_cde"])
    print("追加后总项数量:", len(gen.get_terms()))

    # 若需要一次性全部：
    # gen.clear()
    # gen.generate_all()
    # print("全部模式生成数量:", len(gen.get_terms()))