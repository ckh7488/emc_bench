# R5 구매 품번을 적용한 계산

[통합 BOM](BOM.csv)의 품번과 [실장 위치](scope.csv)를 [부품 정격](parts.csv)에 연결했다. 이번 구매 품번 조정으로 PCB를 수정할 근거는 발견되지 않았다. 아래 값은 모두 **제작 전 계산**이다. 제조사 부품 측정과 조립한 기판의 측정은 구별한다.

## 01, 02와 05 수신 경로

- **01**에서 [TE 35212K0FT](https://www.te.com/en/product-5-2176070-6.html)는 전원 감지 R2다. 정격 2 kΩ ±1% 2 W 2512를 유지했다. RF 계산에서는 C10·11의 [TDK 직류 바이어스 특성](https://product.tdk.com/en/system/files?file=dam%2Fdoc%2Fproduct%2Fcapacitor%2Fceramic%2Fmlcc%2Fcharasheet%2Fc3216x7s2a225k160ab.pdf) 그래프 근삿값을 사용했다. 양극 C10은 24 V에서 약 1.52 µF, 60 V에서 약 0.62 µF, 귀환선 C11은 0 V 근처에서 2.2 µF로 두었다. C6은 기존 6 µF와 3 µF 가정이다. [M2.4의 측정 가지와 기존 배선 모델](../lisn/M24/verify.py)에서 5 µH는 0.15~108 MHz, 50 µH는 0.15~30 MHz를 계산했다. J5 50 Ω, 05 직결, 05 앞 5 ns 케이블에서 양 선의 최대 임피던스 크기 오차는 9.43%다. 30 MHz까지 J5 단독 최저 전달은 −0.892 dB (전압 0.902배)다. 이 결과로 센서 과도 내량을 판단하지 않는다.
- **02**는 두 보드의 R·C 종단과 [Würth 744272222](https://www.we-online.com/components/products/datasheet/744272222.pdf)의 [WE4 축약 행렬](../isn/r1.py)을 사용했다. 2.2 mH의 ±40%는 100 kHz 소신호 정격이다. 전 대역을 단일 인덕터로 바꾸지 않았다. L51은 100/120 nH, C52는 22/27 pF이고 기존 합성값에 포함된 추정분 112 nH와 4 pF를 각각 한 번씩만 합산했다. [기존 결과](../isn/M42/nominal.csv)와 05 직결 및 0.46 m 케이블을 대조했다. 05 직결 시 0.15~30 MHz에서 2쌍은 141.82~152.08 Ω, 4쌍은 137.08~150.80 Ω이다. 수제 권선의 누설과 결합은 여전히 추정값이다.
- **05A와 05B** 모두 68.1 Ω, 154 Ω, 68.1 Ω의 π형 패드를 사용한다. 저항만 계산하면 −16.077 dB (전압 0.1571배)다. [M4.2 회로](../limiter/RX_M42/RX4.lib)와 구매 저항 5개, Murata C0G 100 nF 4개, BAT15-04W 2개, NUP2114 1개의 대응을 확인했다. [기존 소신호 S 계산](../limiter/RX_M42/S.csv)은 0.15~108 MHz에서 −16.136~−16.087 dB (전압 0.1560~0.1569배)다. 다이오드와 배선은 등가모델이다. 큰 신호의 클램프나 장비 연결 안전을 소신호 이득으로 판정하지 않는다.

## 07~09

07의 두 경로는 50 Ω 부하에서 입력 150.39 Ω, 150 Ω 소스에서 출력 49.93 Ω이다. 08의 J8은 49.9 Ω, J9와 J7은 각각 150 Ω, J3은 75 Ω이다. 분배기 나머지 두 포트를 50 Ω으로 종단하면 입력은 51.1 Ω이다. 09의 TP7은 50 Ω이다. 모두 구입 저항의 공칭값 계산이다.

## 재현

이 폴더에서 Python과 NumPy로 `python simulate_parts.py --check`를 실행해 [현행 계산표](model_results.csv)의 7종 50행을 대조한다. `--check`를 빼면 현행 표를 다시 쓴다. dB 열은 전달 방향 부호를 따르며 `Voltage_ratio`는 같은 기준 임피던스에서의 진폭비다. 표시 자릿수는 회귀 비교용이다.

<details>
<summary>이전 계산 이력 · 12~16은 현행 제작·구매·시험에서 제외</summary>

[13장 구성 계산표](archive/model_results_13.csv)는 `python simulate_parts.py --legacy --check`로 대조한다. 제조사 ZIP의 두 파일 해시를 확인하며 오프라인에서는 `--gali 원본.zip`을 추가한다.

12~15는 각 J1에 Cinch 142-0701-851을 쓰는지 대조했다. 이 품번만으로 프로브의 감도나 절대 전계·자계를 추정하지 않았다.

## 16 프리앰프

단종된 [Murata GRM21BR71H104KA01L](https://www.digikey.com/en/products/detail/murata-electronics/GRM21BR71H104KA01L/586718) 대신 C28·29에 [KEMET C0805C104K5RACTU](https://yageogroup.com/download/specsheet/C0805C104K5RACTU)를 넣는다. 양쪽 모두 0805, 100 nF, 50 V, X7R, ±10%다.

| 주파수 | 16 J2에서 J3까지 계산 | [TBWA2 제조사 표](https://www.tekbox.com/product/TBWA2_Manual.pdf#page=2) | 16과 05를 직결한 계산 |
|---|---|---|---|
| 100 MHz | 20.27 dB (전압 10.31배) | 20.2 dB (10.23배) | 4.17 dB (1.62배) |
| 500 MHz | 20.08 dB (10.09배) | 20.0 dB (10.00배) | 05 모델 범위 밖 |
| 1 GHz | 19.87 dB (9.85배) | 19.8 dB (9.77배) | 05 모델 범위 밖 |

- [Mini-Circuits GALI-74+ 원본 S2P](https://www.minicircuits.com/pages/s-params/GALI-74+_S2P.zip) 중 25 °C, 입력 −20 dBm(10 µW), 64 mA와 80 mA의 복소 산란계수를 썼다. 주파수와 전류를 복소 평면에서 선형 보간했다. 75.67 mA는 [기존 설계 추정](../preamp/analysis/small.py)이다. 50 MHz 미만에는 외삽하지 않았다.
- KEMET 자료 2쪽의 임피던스 크기와 등가 직렬 저항을 50 MHz부터 1 GHz까지 9곳에서 읽었다. 공진보다 높은 구간에서 유도성으로 환산해 [기존 회로](../preamp/analysis/network.py)의 콘덴서 두 개만 교체했다. 패드 기생 성분은 유지했다. 동일한 증폭기 데이터에서 기존 집중소자 근사 대비 최대 차이는 700 MHz에서 −0.021 dB (전압 0.9976배)다. 두 부품의 실측 차이는 미확인이다.
- [기존 표](../preamp/analysis/r54.csv)의 100 MHz 수치와 달라진 주된 이유는 증폭기 위상과 반사를 포함한 계산 방식이다. 릴레이·배선은 기존 근사다. L5와 L9의 직류저항만 각각 [1.60 Ω](https://www.digikey.com/en/products/detail/tdk/B82422A1103K100/697370), [0.08 Ω](https://www.we-online.com/components/products/datasheet/744760027A.pdf)으로 바꾼 경우도 별도 계산했다. 바이어스는 고정했으며 생산 편차 전부를 대표하지 않는다.

</details>
