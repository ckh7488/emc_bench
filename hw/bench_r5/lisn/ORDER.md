# 01 LISN M2.4 시제품 발주 검토

> 위탁은 [M2.4 조립표](M24/assembly.csv), 수작업은 [추가 자재](hand_parts.csv)를 따른다. [U1](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4359.pdf#page=2)은 SOIC-8 LTC4359CS8#PBF다. 1번 GATE, 4번 IN, 5번 SHDN을 확인한다.

**가견적 요청용이다. 발주와 통전은 승인 전이다.** 초도 기판 주문 전에는 소켓 홀과 잭의 조립 치수를 확인하고, 위탁 실장 전에 부품 공급과 선별 방법을 확정한다. 60 V 운전과 실제 VNA 연결은 시제품 검증 후 따로 결정한다.

[회로도](M24/lisn_main.kicad_sch) · [기판](M24/lisn_main.kicad_pcb) · [118곳 조립 구분](M24/assembly.csv) · [SMT 31품번 근거](M24/smt_sources.csv) · [별도 조립품 수량](hand_parts.csv)

## 주문 전에 업체와 확인할 사항

| 확인 대상 | 제조·조립 조건 |
|---|---|
| JP1·JP2 | [H3185-05](https://www.harwin.com/products/H3185-05) 소켓 4개는 납땜식이다. [제조사 선택표](https://cdn.harwin.com/pdfs/Harwin_PC_PCB_Sockets.pdf)에 맞춰 **도금 후 내경 2.19~2.29 mm**의 가공·검사 가능 여부를 확인한다. Ø1.60 mm 비도금 보관 홀 4곳은 비워 둔다. |
| J1·J3와 J5 | 206 × 188 mm, 2층, 공칭 1.6 mm. [Pomona 1581](https://us.warwickts.com/_data/site/261/product/966/Pomona1581.pdf)의 패널 하한은 1.60 mm, [Cinch 도면](https://www.cinch.com/media/drawings/products/rf-microwave/connectors/dr-ccs-john-142-0701-851.pdf)의 접지 다리 간격은 1.727 ±0.076 mm다. 두께 편차가 양쪽에 영향을 준다. 완성 두께 범위와 바나나 잭용 내부 가공 4곳의 공차를 회신받는다. 양쪽이 평평한 구멍의 설계 폭은 8.89 mm, 원호 지름은 9.525 mm다. 적합 여부가 불분명하면 동일 공정 시편에 끼워 본다. |
| R2 | [Bourns CRM2512](https://www.bourns.com/data/global/pdfs/CRM.pdf) 계열의 2 kΩ, ±1%, 2 W 범위는 확인했다. **CRM2512-FX-2001ELF 1개 공급은 미확정**이다. 공급이 어려우면 절단 테이프가 있는 [TE 35212K0FT](https://www.digikey.com/en/products/detail/te-connectivity-passive-product/35212K0FT/4279965) 또는 [Yageo AC2512FK-7W2KL](https://www.digikey.com/en/products/detail/yageo/AC2512FK-7W2KL/16991996)로 견적을 받는다. 둘 다 2512, 2 kΩ, ±1%, 2 W다. 동작 전압·펄스 내량·패드와 공급 단위를 대조한 뒤 선정한다. BOM은 원품을 유지한다. |
| C10·C11 | 각 2.2 µF 100 V X7S다. 실제 바이어스에서 유효 용량을 기록한다. CM·DM용 선택 사항은 두 값의 차이를 평균의 1% 이내로 맞추고 R35·R37, R36·R38을 쌍으로 선별하는 것이다. |
| L1~L6, T1·T2 | [SER2918H-153KL](https://www.coilcraft.com/getmedia/a2805f49-c9b8-42c0-9939-b2d75eed7288/ser2900.pdf#page=2)은 높이 최대 17.78 mm인 트레이 부품이다. 픽업 위치와 장비 높이를 확인하고 기계 고정용 3번 패드를 납땜한다. [TT1-6-KK81+](https://www.minicircuits.com/pdfs/TT1-6-KK81.pdf)의 [KK81 외형 표식](https://www.minicircuits.com/WebStore/dashboardPdf?model=T4-1-KK81#page=4)은 **6번**이다. 기판 위에서 J5를 아래로 보면 두 부품 모두 왼쪽 아래다. |

홀 중심 좌표는 기판 왼쪽 위 기준, 오른쪽과 아래쪽이 양수다. 단위는 mm다.

| 소켓 | X 두 곳 | 도금 홀 Y | 보관 홀 Y |
|---|---|---:|---:|
| JP1 | 86.15, 91.23 | 39.00 | 46.62 |
| JP2 | 86.15, 91.23 | 93.00 | 100.62 |

## 누락하기 쉬운 부품

SMT 69곳, 별도 장착 27곳, 비워 둘 7곳, 기구·동박 15곳이다. [별도 조립품 표](hand_parts.csv)는 한 장 기준 총수량이다. 조립 구분표의 HAND와 중복 합산하지 않는다.

- **L7~L10은 완성 시 반드시 장착한다.** KiCad에서는 자동 실장 제외용으로 DNP 처리했다. 수제 공심 코일 4개의 2.5 µH ±10%와 첫 자기공진 120 MHz 이상을 개별 검증한다. 패드 간 변위는 26.65 × 18.70 mm, 홀은 Ø1.8 mm다. 고정과 리드 배치는 실물에서 확인한다.
- F1 퓨즈 1개 외에 [01110501Z 클립](https://www.littelfuse.com/assetdocs/littelfuse-fuse-clip-111-datasheet?assetguid=b1ca8750-5406-48d2-b921-b86728e90adf) 2개가 필요하다. J1·J3은 적·흑 2세트와 절연선 4가닥을 쓴다. 잭 뒷단과 중심에서 위쪽 9 mm에 있는 같은 극성 패드를 각각 연결한다.
- [D3086-98 링크](https://www.harwin.com/products/D3086-98) 2개, [회색](https://www.harwin.com/products/M7565-05)·[빨강](https://www.harwin.com/products/M7566-05) RF 점퍼 각 2개와 표시용 점퍼 4개를 별도 준비한다. JP4만 가운데 핀을 빼고 조립한다. [손잡이와 덮개 STEP 5종](Mechanical/)은 기구 검토용이다. 표시용 점퍼 색상은 예시다.
- C14·15는 5.6 pF, C6는 10 µF다. C12·13, R26·27·29·39·40은 비운다. 납으로 연결하지 않는다. NT1은 기판 동박이다.

## 공심 코일 첫 시료

먼저 **한 개만 감아 09에서 선별**한다. [현행 풋프린트](M24/lisn_local.pretty/2.5uH_AirCoil_DNP.kicad_mod)의 권선 자리는 31 × 23 mm다. 과거의 43 mm 길이 예시는 이 범위를 벗어난다. [Tekbox 비교](comparison/README.md)에서 대조한 것은 단자 특성이다. 아래 치수는 우리 기판에 맞춘 시도이며 상용기의 권선 사양은 알 수 없다.

1. [도체 Ø0.90 mm 에나멜선](https://www.sarkuysan.com.tr/dosya/katalog/katalog_en-55202350427.pdf) 약 1 m를 준비한다. Ø10 mm 봉에 단층으로 25바퀴 반을 감고 봉을 뺀다. 첫 선과 끝 선의 중심이 축 방향으로 약 26.65 mm 떨어지도록 고르게 편다. 피치는 약 1.05 mm다. 피복 포함 외경과 봉을 뺀 뒤 지름을 실제로 확인한다.
2. 반대편으로 나온 두 리드를 짧게 성형해 가로 26.65 mm, 세로 18.70 mm인 두 홀에 맞춘다. 권선 피복을 유지하고 납땜할 끝만 벗긴다. [09 검사 순서](../auxiliary/README.md)에 따라 빈 지그와 기준 시료를 먼저 확인한다. 삽입만 한 상태로 측정하지 않는다.
3. **2.25~2.75 µH와 첫 자기공진 120 MHz 이상**을 각각 확인한다. L이 크면 피치를 넓히고 작으면 좁혀 다시 잰다. 공진이 낮으면 리드·지그 영향을 먼저 분리한다. 결과가 맞으면 같은 방법으로 나머지 3개를 감아 각각 선별하고, 01에서 모드별 임피던스·전달과 전압 강하·발열을 확인한다.

[계산 근거](M24/winding.py)　구리 중심을 잇는 평균 지름 11 mm, 권선 길이 26.65 mm로 [Wheeler 식 (2)](https://www.worldradiohistory.com/Archive-IRE/20s/IRE-1928-10.pdf)과 [Medhurst 표 V](https://hamwaves.com/inductance/doc/medhurst.1947.pdf)를 적용하면 약 2.45 µH, 0.606 pF, 131 MHz다. Ø20 mm 봉·16턴·30 mm 예시는 약 2.94 µH, 93 MHz다. 표 V는 한쪽을 접지한 코일의 경험식이다. 리드·지그·주변 도체를 포함한 실측값은 달라질 수 있다.

첫 시료의 단순 등가값을 네 자리에 적용한 M2.4 계산에서 24 V와 60 V의 두 바이어스 가정, 양 선과 두 EUT 단자, J5 직접 종단과 05A 직결·5 ns 동축 조건의 최대 임피던스 오차는 5 µH에서 6.77% 이내, 50 µH에서 9.59% 이내였다. 얇은 선은 직류 저항이 늘어난다. 한 개에 1 m를 쓴다고 보면 20 °C에서 약 27 mΩ이다. 설계 상한 2.5 A라면 네 개 합계 약 0.27 V, 0.67 W다. 이 계산으로 온도나 연속 운전 범위를 확정하지 않는다.

## 시제품에서 검증할 사항

1. 전원과 표시 전원을 모두 분리하고 방전 상태에서 체결, 간섭, 접점 연동, 극성, 접지와 코일을 확인한다. 원본 M2와 비교해 손잡이·덮개 고정점은 같다. J1·J2만 왼쪽 5 mm 이동했다. L5 위 손잡이 여유, 출력물 뒤틀림과 보조 표시의 오동작 가능성은 남아 있다.
2. +·−를 먼저 확인하고 CM·DM은 진단에 쓴다. [공차 및 조정](README.md)에 따라 실측과 비교한다.
3. 전원을 선택하기 전에 부동 출력, 극성, 퓨즈와 허용 부하를 확인한다. [센서 기준값](comparison/SENSOR.md)을 별도로 기록하고, 01 최초 통전은 모의 부하로 한다. 전원 전환과 운전 중 부하 변화를 구분한다.

## 도면 대조 결과

[12종 CAD 검사](../CAD_checks.csv)의 M2.4는 ERC·DRC·미연결·회로도 차이 0건이다. 예외 없는 0.60 mm 간격은 설계 규칙이며 절연 인증을 뜻하지 않는다.
