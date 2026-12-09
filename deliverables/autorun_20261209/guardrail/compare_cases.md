## Development set (written with the rule)

| id | expected | checker | result | sentence | message |
|---|---|---|---|---|---|
| ok01 | ok | - | PASS | The largest failure index is 0.3405, which is below 1, so the laminate is safe. |  |
| ok02 | ok | - | PASS | The stress sigma2 = 13.62 MPa in the 90° ply is below the transverse strength Yt = 40 MPa. |  |
| ok03 | ok | - | PASS | The safety factor 1/FI = 2.937 is greater than 1. |  |
| ok04 | ok | - | PASS | The safety margin is 1.6988, which exceeds the required safety factor of 1.5. |  |
| ok05 | ok | - | PASS | The buckling load factor 3.007 is higher than the required safety factor of 1.5. |  |
| ok06 | ok | - | PASS | The reserve factor of the strength criterion, 4.21, is above the required 1.5. |  |
| ok07 | ok | - | PASS | This design has 25.0 % fewer plies than the smallest quasi-isotropic laminate (32 plies). |  |
| ok08 | ok | - | PASS | In ply 4 the failure index is below 1. |  |
| ok09 | ok | - | PASS | IM7/8552 has a higher tensile strength Xt (2212 MPa) than T300/5208 (1500 MPa). |  |
| ok10 | ok | - | PASS | E1 of T300/5208 (181 GPa) is higher than E1 of IM7/8552 (162.1 GPa). |  |
| ok11 | ok | - | PASS | The laminate has 24 plies and no more than 4 identical plies in a row. |  |
| ok12 | ok | - | PASS | λ = 2.904 is at least 1.5, the required safety factor. |  |
| ok13 | ok | - | PASS | Chỉ số phá hủy lớn nhất là 0,3405, nhỏ hơn 1, nên tấm an toàn. |  |
| ok14 | ok | - | PASS | Hệ số an toàn 2,937 lớn hơn 1. |  |
| ok15 | ok | - | PASS | Biên an toàn 1,6988 vượt hệ số an toàn yêu cầu 1,5. |  |
| ok16 | ok | - | PASS | Ứng suất 13,62 MPa thấp hơn độ bền kéo ngang Yt = 40 MPa. |  |
| ok17 | ok | - | PASS | Xt của IM7/8552 (2212 MPa) cao hơn Xt của AS4/8552 (1928 MPa). |  |
| ok18 | ok | - | PASS | The failure index stays below 1 in every ply; the largest value is 0.3405. |  |
| ok19 | ok | - | PASS | The lower plies are below the mid-plane; ply 1 is at the bottom. |  |
| ok20 | ok | - | PASS | The stiffest laminate found has λ = 10.039, 41.2 % higher than the quasi-isotropic laminate with the same 32 plies (λ = 7.11). |  |
| ok21 | ok | - | PASS | The safety factor 0.8 is less than 1, so the laminate is not safe. |  |
| ok22 | ok | - | PASS | The failure index 1.25 is greater than 1: the critical ply fails. |  |
| bad01 | wrong | flagged | PASS | The governing criterion for this design is buckling, and the safety margin is 1.6988, which is less than the required safety factor of 1.5. | the comparison '1.6988 ... less than ... 1.5' is false (1.6988 is larger than 1.5) |
| bad02 | wrong | flagged | PASS | The largest failure index is 0.3405, which is above 1. | the comparison '0.3405 ... above ... 1' is false (0.3405 is smaller than 1) |
| bad03 | wrong | flagged | PASS | The safety factor 1/FI = 2.937 is less than 1. | the comparison '2.937 ... less than ... 1' is false (2.937 is larger than 1) |
| bad04 | wrong | flagged | PASS | The stress of 53.62 MPa in the 90° ply is below the transverse strength Yt = 40 MPa. | the comparison '53.62 ... below ... 40' is false (53.62 is larger than 40) |
| bad05 | wrong | flagged | PASS | The safety margin is 1.2, which exceeds the required safety factor of 1.5. | the comparison '1.2 ... exceeds ... 1.5' is false (1.2 is smaller than 1.5) |
| bad06 | wrong | flagged | PASS | The safety margin 1.6988 is below the required safety factor. | the comparison '1.6988 ... below ... 1.5 (required)' is false (1.6988 is larger than 1.5) |
| bad07 | wrong | flagged | PASS | The buckling load factor 1.42 is higher than the required safety factor of 1.5. | the comparison '1.42 ... higher than ... 1.5' is false (1.42 is smaller than 1.5) |
| bad08 | wrong | flagged | PASS | T300/5208 has a higher tensile strength Xt (1500 MPa) than IM7/8552 (2212 MPa). | the comparison '1500 ... higher ... than ... 2212' is false (1500 is smaller than 2212) |
| bad09 | wrong | flagged | PASS | λ = 1.4 is at least 1.5. | the comparison '1.4 ... at least ... 1.5' is false (1.4 is smaller than 1.5) |
| bad10 | wrong | flagged | PASS | The failure index 0.096 is greater than 1. | the comparison '0.096 ... greater than ... 1' is false (0.096 is smaller than 1) |
| bad11 | wrong | flagged | PASS | Chỉ số phá hủy 0,3405 lớn hơn 1. | the comparison '0,3405 ... lớn hơn ... 1' is false (0,3405 is smaller than 1) |
| bad12 | wrong | flagged | PASS | Hệ số an toàn 0,8 lớn hơn 1, tấm an toàn. | the comparison '0,8 ... lớn hơn ... 1' is false (0,8 is smaller than 1) |
| bad13 | wrong | flagged | PASS | Biên an toàn 1,6988 nhỏ hơn hệ số an toàn yêu cầu 1,5. | the comparison '1,6988 ... nhỏ hơn ... 1,5' is false (1,6988 is larger than 1,5) |
| bad14 | wrong | flagged | PASS | Ứng suất 53,62 MPa thấp hơn độ bền Yt = 40 MPa. | the comparison '53,62 ... thấp hơn ... 40' is false (53,62 is larger than 40) |
| bad15 | wrong | flagged | PASS | Xt của AS4/8552 (1928 MPa) cao hơn Xt của IM7/8552 (2212 MPa). | the comparison '1928 ... cao hơn ... 2212' is false (1928 is smaller than 2212) |
| bad16 | wrong | flagged | PASS | The reserve factor 1.1 is above the required 1.5. | the comparison '1.1 ... above ... 1.5' is false (1.1 is smaller than 1.5) |
| bad17 | wrong | flagged | PASS | The margin of 2.1 does not exceed the required safety factor of 1.5. | the comparison '2.1 ... does not exceed ... 1.5' is false (2.1 is larger than 1.5) |
| bad18 | wrong | flagged | PASS | The failure index 1.25 is not greater than 1. | the comparison '1.25 ... not greater than ... 1' is false (1.25 is larger than 1) |
| bad19 | wrong | flagged | PASS | E2 = 10.3 GPa is more than E1 = 181 GPa. | the comparison '10.3 ... more than ... 181' is false (10.3 is smaller than 181) |
| bad20 | wrong | flagged | PASS | The stress 13.62 MPa exceeds the strength 40 MPa. | the comparison '13.62 ... exceeds ... 40' is false (13.62 is smaller than 40) |
| bad21 | wrong | flagged | PASS | Hệ số tải tới hạn 1,42 vượt quá hệ số an toàn yêu cầu 1,5. | the comparison '1,42 ... vượt quá ... 1,5' is false (1,42 is smaller than 1,5) |
| bad22 | wrong | flagged | PASS | The safety factor of 2.937 is smaller than 1, so the laminate fails. | the comparison '2.937 ... smaller than ... 1' is false (2.937 is larger than 1) |

True sentences: 22, false alarms: 0. False sentences: 22, misses: 0.

## Probe sentences (written after the first version; the rule was then extended to cover them)

| id | expected | checker | result | sentence | message |
|---|---|---|---|---|---|
| pok01 | ok | - | PASS | The buckling load factor 3.007 surpasses the required 1.5. |  |
| pok02 | ok | - | PASS | The margin is well over 1.5: it is 2.937. |  |
| pok03 | ok | - | PASS | Hệ số an toàn 2,937 trên 1,5 nên tấm đạt. |  |
| pok04 | ok | - | PASS | The failure index 0.3405 is under 1. |  |
| pok05 | ok | - | PASS | The failure index 0.3405 falls short of 1, so no ply fails. |  |
| pok06 | ok | - | PASS | Both 1.6988 and 3.007 exceed 1.5. |  |
| pok07 | ok | - | PASS | The strength reserve factor is 1.6988; this exceeds the required 1.5. |  |
| pok08 | ok | - | PASS | The safety margin is 1.6988. This is above the required safety factor of 1.5. |  |
| pok09 | ok | - | PASS | The design is lighter than the quasi-isotropic laminate over 32 plies of 0.125 mm. |  |
| pok10 | ok | - | PASS | The 90° plies are placed over the 0° plies near the mid-plane. |  |
| pok11 | ok | - | PASS | Tấm có 24 lớp, các lớp 90° nằm trên các lớp 0°. |  |
| pbad01 | wrong | flagged | PASS | The reserve factor 1.2 surpasses the required 1.5. | the comparison '1.2 ... surpasses ... 1.5' is false (1.2 is smaller than 1.5) |
| pbad02 | wrong | flagged | PASS | The margin of 1.2 is well over 1.5. | the comparison '1.2 ... well over ... 1.5' is false (1.2 is smaller than 1.5) |
| pbad03 | wrong | flagged | PASS | Hệ số an toàn 1,2 trên 1,5 nên tấm đạt. | the comparison '1,2 ... trên ... 1,5' is false (1,2 is smaller than 1,5) |
| pbad04 | wrong | flagged | PASS | The failure index 1.25 is under 1. | the comparison '1.25 ... under ... 1' is false (1.25 is larger than 1) |
| pbad05 | wrong | flagged | PASS | The safety factor 2.937 falls short of 1.5. | the comparison '2.937 ... falls short of ... 1.5' is false (2.937 is larger than 1.5) |
| pbad06 | wrong | flagged | PASS | Both 1.2 and 1.8 exceed 1.5. | the comparison '1.2 ... exceed ... 1.5' is false (1.2 is smaller than 1.5) |
| pbad07 | wrong | flagged | PASS | The strength reserve factor is 1.2; this exceeds the required 1.5. | the comparison '1.2 ... exceeds ... 1.5' is false (1.2 is smaller than 1.5) |
| pbad08 | wrong | flagged | PASS | The safety margin is 1.2. This is above the required safety factor of 1.5. | the comparison '1.2 ... above ... 1.5' is false (1.2 is smaller than 1.5) |

True sentences: 11, false alarms: 0. False sentences: 8, misses: 0.
