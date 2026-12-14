# R5 조립성 점검

## 초도 제작 전 확인할 두 치수

1. J1 USB4105-GF-A의 기구 홀과 동박 간격은 0.2098 mm다. 현 프로젝트 0.20 mm 조건을 만족한다. 10.0.8의 0.25 mm 별도 진단에서 동일한 홀 두 곳의 A1·B12, A12·B1이 네 건으로 보고된다. 제조사의 홀 가공·정렬 허용차를 확인한다. R5.3에서도 J1 패드와 홀은 동일하다. KiCad 10.0.0에서는 추가 경고가 재현되지 않아 기존 10.0.8 진단을 보존했다.
2. [Cinch 142-0701-851 도면](https://www.cinch.com/media/drawings/products/rf-microwave/connectors/dr-ccs-john-142-0701-851.pdf)의 삽입부 최소 폭 1.651 mm와 PCB 완성 두께를 비교한다. 1.60 mm 공칭에서 +10%라면 1.76 mm여서 일부 조합은 끼워지지 않는다. 납과 마감 두께를 포함한 완성품 시험편으로 먼저 맞춰 본다.

J1은 [GCT USB4105 도면](https://gct.co/files/drawings/usb4105.pdf#page=1)의 기본 고정 다리 0.95 mm형이다. 실드 고정용 도금 슬롯은 0.60 × 1.40 mm 2개와 0.60 × 1.70 mm 2개다. 4곳 모두 상면 페이스트에 포함했다. 1.6 mm 기판에서 고정 다리가 뒷면으로 돌출되지 않으므로 위탁업체에 슬롯 납땜 방법과 검사 범위를 확인한다. 커넥터 고정 상태와 네 곳의 접합을 확인하기 전에는 케이블을 꽂지 않는다.

J2·3 양면 GND 패드는 보드 끝에서 0.25~4.71 mm, 중심선에서 양쪽 3.43~4.81 mm다. 공칭 접지 다리의 길이 4.75 mm와 폭 약 1.02 mm 중 길이 약 4.46 mm가 패드와 겹친다. 신호 패드는 0.75 × 1.60 mm, 공칭 중심핀은 지름 0.76 mm, 길이 1.88 mm다. 손납땜 시 좌우 위치와 젖음 상태를 확대 확인한다. 탭 예상 위치의 앞뒤 여덟 면에서 비아와 노출 실크 간섭을 찾지 못했다. SMA 접지 패드에 페이스트 개구를 추가하지 않았다.

## 출력 배선

R35의 2번 패드에서 K2의 14번 핀까지 상면 0.29 mm 배선은 약 13.24 mm다. C32의 2번 패드도 이 선에 연결된다. 별도 고정 감쇠망이나 미실장 다이오드용 분기는 없다. [조정 부품 8개의 인접 패드 간격](verify/hand_clearance.csv)은 최소 2.005 mm다. 핀셋 접근과 납땜성은 실물로 확인한다.

## 핀·극성 확인

[151개 핀 대조](verify/hardware_pins.csv)와 [실장 위치](verify/positions.csv)는 실제 PCB에서 추출했다. 자동 대조 범위는 지정 핀과 네트, 선택 치수다. 부품 실물을 끼워 본 검사는 남아 있다.

| 부품 | 확인 사항 | 근거 |
|---|---|---|
| U9 MAX40200AUK+T | SOT-23-5, 1·3 입력 및 EN, 2 GND, 4 NC, 5 VPROT. 전류 차단이나 절연 기능은 없다. | [Analog Devices](https://www.analog.com/media/en/technical-documentation/data-sheets/max40200.pdf) |
| U4 AP2112K | SOT-23-5, 1·3 V5, 2 GND, 4 NC, 5 V33 | [Diodes](https://www.diodes.com/datasheet/download/AP2112.pdf) |
| U5 TPS22918DBVR | SOT-23-6, 1 V5, 2 GND, 3 ON, 4 CT, 5 QOD, 6 VSW | [TI](https://www.ti.com/lit/ds/symlink/tps22918.pdf) |
| U6 MCP1661T-E/OT | SOT-23-5, 1 SW, 2 GND, 3 FB, 4 EN, 5 VSW. D2 캐소드가 BOOST다. | [Microchip 표 3-1](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/20005315B.pdf) |
| U7 MIC5209YM | SOIC-8 가변형, 1 EN, 2 IN, 3 OUT, 4 ADJ, 5~8 접지. R21 1 Ω은 C22·23 공통 직렬 ESR이다. | [Microchip 표 3-1 및 출력 안정성](https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MIC5209-500mA-Low-Noise-LDO-Regulator-DS20005720B.pdf) |
| U8 GALI-74+ | SOT-89, 1 RF 입력, 2·4 접지, 3 RF 출력과 바이어스. 탭의 접지 납땜을 확인한다. | [Mini-Circuits](https://www.minicircuits.com/pdfs/GALI-74%2B.pdf) |
| U2 TBD62003AFWG-EL | FWG형 1.27 mm 피치, 1·2 입력, 8 GND, 9 공통 V5, 16 K_SINK, 15 BOOST_G. Q1 P채널로 U6 EN을 구동한다. | [Toshiba](https://toshiba.semicon-storage.com/info/TBD62003AFWG_datasheet_en_20150724.pdf?did=29886&prodName=TBD62003AFWG) |
| K1·2 1462051-2 | HF3 53, 단안정 50 Ω 5 V. 1 V5, 11 K_SINK, 6 공통, 20 우회, 14 증폭. 상면 기준 1.27 mm 피치 양쪽 16개 패드 좌표를 확인했다. | [TE 부품](https://www.te.com/en/product-1462051-2.html) · [단안정 접점도와 50 Ω 패턴 3~4쪽](https://media.onlinecomponents.com/productfiles/mf-PB/PB-HF351.pdf#page=3) |
| D1 LTST-C150KRKT | 적색 상면발광 3.2 × 1.6 mm. 캐소드 표식을 오른쪽 1번 GND에 맞춘다. 2번 A는 R7로 간다. 보드에 광학 홀이 없어 역장착형 C230은 쓰지 않는다. | [Lite-On 도면](https://www.mouser.com/datasheet/2/239/Lite-On-LTST-C150KRKT-1175298.pdf) · [특성표](https://optoelectronics.liteon.com/upload/download/DS-22-99-0149/LTST-C150KRKT.pdf) |

## 전원과 표시 여유

- [HF3 코일 표](https://static6.arrow.com/aropdfconversion/553c3dc2437f22e0986633eb4a6fddffdd68af25/engds108980003.pdf)의 23 °C 초기값은 코일당 178 Ω ±10%, 동작 전압 3.75 V다. 5 V 공칭 두 코일은 합계 약 56.2 mA다. V5 4.2 V, 160.2 Ω 두 코일이면 공통 드라이버와 공통 배선의 합계가 9.61 Ω 미만이어야 3.75 V를 넘긴다. U2의 5 V 입력 측정치를 3.3 V GPIO 구동에 그대로 적용하지 않았다. 저전압·고온에서 코일 양단과 실제 접점을 확인한다.
- R15·16 승압 목표는 1.227 × (1 + 71.5/10) ≈ 10.00 V다. R18~20의 LDO 목표는 1.242 × (1 + 59.499/10) ≈ 8.63 V다. 4.25 V, 효율 65%, 10 V측 100 mA, 코일 60 mA와 제어부 40 mA를 가정하면 입력은 약 462 mA다. 500 mA 허가 후에도 돌입·리플·온도 여유를 재검사한다. USB-C CC 저항만으로 전류 허가를 단정하지 않는다.
- [STM32F072CBT6](https://www.st.com/resource/en/datasheet/stm32f072r8.pdf)의 PB2 20번이 R7 1 kΩ ±1%를 통해 D1을 켠다. 3.3 V와 VF 2.0 V 가정에서 약 1.3 mA다. VF 2.0 V는 20 mA 시험값이라 실제 저전류 밝기는 확인해야 한다. 3.6 V, 990 Ω에 LED 단락을 가정해도 전류 상한은 3.64 mA다. PB2 정상 저레벨, 감시 오류 고레벨이며 PWM을 사용하지 않는다.
