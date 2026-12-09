"""
Sentences for the comparison rule of the guardrail (python/compare_check.py), written in the style of the
explanations of the three branches (analysis, design, material questions), English and Vietnamese.

Each case: (id, sentence, threshold, expected)
  threshold: the required value known to the program (design: required safety factor), or None
  expected : "ok"    = every comparison in the sentence is true, nothing must be flagged (a flag = false alarm)
             "wrong" = at least one comparison is false, it must be flagged (no flag = miss)
The numbers are those of the real runs of this project (baseline demo of 2026-12-09, design results, CSV rows).
"""

CASES = [
    # ------------------------------------------------------------------ true comparisons (must NOT be flagged)
    ("ok01", "The largest failure index is 0.3405, which is below 1, so the laminate is safe.", None, "ok"),
    ("ok02", "The stress sigma2 = 13.62 MPa in the 90° ply is below the transverse strength Yt = 40 MPa.", None, "ok"),
    ("ok03", "The safety factor 1/FI = 2.937 is greater than 1.", None, "ok"),
    ("ok04", "The safety margin is 1.6988, which exceeds the required safety factor of 1.5.", 1.5, "ok"),
    ("ok05", "The buckling load factor 3.007 is higher than the required safety factor of 1.5.", 1.5, "ok"),
    ("ok06", "The reserve factor of the strength criterion, 4.21, is above the required 1.5.", 1.5, "ok"),
    ("ok07", "This design has 25.0 % fewer plies than the smallest quasi-isotropic laminate (32 plies).", 1.5, "ok"),
    ("ok08", "In ply 4 the failure index is below 1.", None, "ok"),
    ("ok09", "IM7/8552 has a higher tensile strength Xt (2212 MPa) than T300/5208 (1500 MPa).", None, "ok"),
    ("ok10", "E1 of T300/5208 (181 GPa) is higher than E1 of IM7/8552 (162.1 GPa).", None, "ok"),
    ("ok11", "The laminate has 24 plies and no more than 4 identical plies in a row.", 1.5, "ok"),
    ("ok12", "λ = 2.904 is at least 1.5, the required safety factor.", 1.5, "ok"),
    ("ok13", "Chỉ số phá hủy lớn nhất là 0,3405, nhỏ hơn 1, nên tấm an toàn.", None, "ok"),
    ("ok14", "Hệ số an toàn 2,937 lớn hơn 1.", None, "ok"),
    ("ok15", "Biên an toàn 1,6988 vượt hệ số an toàn yêu cầu 1,5.", 1.5, "ok"),
    ("ok16", "Ứng suất 13,62 MPa thấp hơn độ bền kéo ngang Yt = 40 MPa.", None, "ok"),
    ("ok17", "Xt của IM7/8552 (2212 MPa) cao hơn Xt của AS4/8552 (1928 MPa).", None, "ok"),
    ("ok18", "The failure index stays below 1 in every ply; the largest value is 0.3405.", None, "ok"),
    ("ok19", "The lower plies are below the mid-plane; ply 1 is at the bottom.", None, "ok"),
    ("ok20", "The stiffest laminate found has λ = 10.039, 41.2 % higher than the quasi-isotropic laminate with the "
             "same 32 plies (λ = 7.11).", None, "ok"),
    ("ok21", "The safety factor 0.8 is less than 1, so the laminate is not safe.", None, "ok"),
    ("ok22", "The failure index 1.25 is greater than 1: the critical ply fails.", None, "ok"),

    # ------------------------------------------------------------------ false comparisons (MUST be flagged)
    ("bad01", "The governing criterion for this design is buckling, and the safety margin is 1.6988, which is less "
              "than the required safety factor of 1.5.", 1.5, "wrong"),           # the known bug of the demo log
    ("bad02", "The largest failure index is 0.3405, which is above 1.", None, "wrong"),
    ("bad03", "The safety factor 1/FI = 2.937 is less than 1.", None, "wrong"),
    ("bad04", "The stress of 53.62 MPa in the 90° ply is below the transverse strength Yt = 40 MPa.", None, "wrong"),
    ("bad05", "The safety margin is 1.2, which exceeds the required safety factor of 1.5.", 1.5, "wrong"),
    ("bad06", "The safety margin 1.6988 is below the required safety factor.", 1.5, "wrong"),
    ("bad07", "The buckling load factor 1.42 is higher than the required safety factor of 1.5.", 1.5, "wrong"),
    ("bad08", "T300/5208 has a higher tensile strength Xt (1500 MPa) than IM7/8552 (2212 MPa).", None, "wrong"),
    ("bad09", "λ = 1.4 is at least 1.5.", 1.5, "wrong"),
    ("bad10", "The failure index 0.096 is greater than 1.", None, "wrong"),
    ("bad11", "Chỉ số phá hủy 0,3405 lớn hơn 1.", None, "wrong"),
    ("bad12", "Hệ số an toàn 0,8 lớn hơn 1, tấm an toàn.", None, "wrong"),
    ("bad13", "Biên an toàn 1,6988 nhỏ hơn hệ số an toàn yêu cầu 1,5.", 1.5, "wrong"),
    ("bad14", "Ứng suất 53,62 MPa thấp hơn độ bền Yt = 40 MPa.", None, "wrong"),
    ("bad15", "Xt của AS4/8552 (1928 MPa) cao hơn Xt của IM7/8552 (2212 MPa).", None, "wrong"),
    ("bad16", "The reserve factor 1.1 is above the required 1.5.", 1.5, "wrong"),
    ("bad17", "The margin of 2.1 does not exceed the required safety factor of 1.5.", 1.5, "wrong"),
    ("bad18", "The failure index 1.25 is not greater than 1.", None, "wrong"),
    ("bad19", "E2 = 10.3 GPa is more than E1 = 181 GPa.", None, "wrong"),
    ("bad20", "The stress 13.62 MPa exceeds the strength 40 MPa.", None, "wrong"),
    ("bad21", "Hệ số tải tới hạn 1,42 vượt quá hệ số an toàn yêu cầu 1,5.", 1.5, "wrong"),
    ("bad22", "The safety factor of 2.937 is smaller than 1, so the laminate fails.", None, "wrong"),
]

# Probe sentences written AFTER the first version of the rule was tested (phrasings it missed, 2026-12-09). The rule
# was then extended to cover them, so they are a regression set, not an independent measure of the miss rate.
PROBES = [
    ("pok01", "The buckling load factor 3.007 surpasses the required 1.5.", 1.5, "ok"),
    ("pok02", "The margin is well over 1.5: it is 2.937.", 1.5, "ok"),
    ("pok03", "Hệ số an toàn 2,937 trên 1,5 nên tấm đạt.", 1.5, "ok"),
    ("pok04", "The failure index 0.3405 is under 1.", None, "ok"),
    ("pok05", "The failure index 0.3405 falls short of 1, so no ply fails.", None, "ok"),
    ("pok06", "Both 1.6988 and 3.007 exceed 1.5.", 1.5, "ok"),
    ("pok07", "The strength reserve factor is 1.6988; this exceeds the required 1.5.", 1.5, "ok"),
    ("pok08", "The safety margin is 1.6988. This is above the required safety factor of 1.5.", 1.5, "ok"),
    ("pok09", "The design is lighter than the quasi-isotropic laminate over 32 plies of 0.125 mm.", 1.5, "ok"),
    ("pok10", "The 90° plies are placed over the 0° plies near the mid-plane.", 1.5, "ok"),
    ("pok11", "Tấm có 24 lớp, các lớp 90° nằm trên các lớp 0°.", 1.5, "ok"),
    ("pbad01", "The reserve factor 1.2 surpasses the required 1.5.", 1.5, "wrong"),
    ("pbad02", "The margin of 1.2 is well over 1.5.", 1.5, "wrong"),
    ("pbad03", "Hệ số an toàn 1,2 trên 1,5 nên tấm đạt.", 1.5, "wrong"),
    ("pbad04", "The failure index 1.25 is under 1.", None, "wrong"),
    ("pbad05", "The safety factor 2.937 falls short of 1.5.", 1.5, "wrong"),
    ("pbad06", "Both 1.2 and 1.8 exceed 1.5.", 1.5, "wrong"),
    ("pbad07", "The strength reserve factor is 1.2; this exceeds the required 1.5.", 1.5, "wrong"),
    ("pbad08", "The safety margin is 1.2. This is above the required safety factor of 1.5.", 1.5, "wrong"),
]
# Known phrasings NOT covered (no rule): "twice", "double", "half of", qualitative comparisons without a second
# number ("a low margin", "significantly higher").
