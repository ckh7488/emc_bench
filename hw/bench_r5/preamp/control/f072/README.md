# 16 R5.4 초도 제어와 시험

대상은 STM32F072CBT6다. 제어 로직을 호스트에서 시험하고 Cortex-M0 바이너리를 만들었다. 실제 보드에서 USB 열거, 전류, 표본 시점, 전압 오차, 릴레이와 차단 시간을 확인해야 한다. RF 검출과 접점 피드백은 없다.

## 빌드

PlatformIO packages 폴더에 toolchain-gccarmnoneeabi 7.2.1과 framework-stm32cubef0 1.11.6의 CMSIS가 있는 환경에서 [TinyUSB 0.18.0](https://github.com/hathach/tinyusb/tree/0.18.0)을 별도 폴더에 풀고 실행한다. 경로는 실제 설치 위치로 지정한다.

    python build.py <packages> <tinyusb-0.18.0> <output>

amp.elf, amp.map, amp.bin을 만든다. 빌드 과정에서 장치에 쓰지 않는다. USB 예제 VID/PID 0xCAFE/0x4001은 독립된 벤치 식별용이다. 배포 제품에는 자체 ID를 사용한다. 전원 허용량은 USB 열거만으로 검증할 수 없다.

## 최초 시운전

1. 무전원에서 R15 71.5 kΩ, R19 59 kΩ, R20 499 Ω, R30 47 Ω과 J1의 도금 슬롯 네 곳을 대조한다. J2·3에는 각각 정격 50 Ω 부하를 둔다. 시험 전원과 디버거 접지, SMA 외피 사이의 귀환 경로를 확인한다.
2. J4는 1 V33 감시 전용, 2 SWDIO, 3 SWCLK, 4 GND다. 외부에서 V33을 공급하지 않는다. 전원 차단 상태에서 SWD를 배선한다. 검증용 전류 제한 전원으로 단락과 USB 역급전 여부를 확인한다. SWD로 amp.elf를 기록하고 읽기 대조한다. 재설정 시 PB0·1·10·11은 꺼지고 무전원 접점이 우회인지 확인한다.
3. 안전성을 확인한 시험용 USB 호스트에서 CDC 포트를 연다. pyserial 설치 후 이 폴더에서 아래 명령의 COM번호를 실제 장치로 바꾼다.

       python console.py COM번호

4. STATUS 응답의 mV 순서는 V5, BOOST, V9, POST다. PA3·2·0·1 순으로 읽어 표시한다. TP5·4·2·3과 비교한다. 초기값은 100 kΩ/33 kΩ 분압과 VREFINT 교정값으로 계산한다. 앰프가 꺼져 있을 때 세 후단 전압이 모두 1 V 이하인지 확인한다.
5. 500 mA 전원 여유, 부하와 입력 제한이 확인된 시험 구성에서만 ARM DUMMY 500을 입력한다. START 후 STATUS로 AMP 진입을 확인한다. 콘솔은 KEEP을 약 100 ms마다 보낸다. 500 ms 이상 끊기거나 USB가 끊기면 구동을 끈다. 워치독은 별도다. 전원이 사라지면 표시등도 꺼질 수 있다.
6. MEASURE 동안 받은 STOP은 END를 받으면 실행한다. 정상 정지는 END, STOP 순이다. BYPASS와 실제 접점을 확인한다. TRIP은 잠금과 무관하게 즉시 구동을 끈다. 통신 연결이 남아 있으면 QUIT도 TRIP을 보내고 종료한다. 재시동은 원인을 해소하고 잔류 전압이 정상일 때 CLEAR, 상태 확인, 새 ARM과 START 순이다.

## 관찰할 값

V5 4.2~5.3 V, BOOST 9.5~10.5 V, V9 8.35~8.90 V, POST 4.1~6.0 V, 추정 바이어스 64~90 mA는 초기 제어 조건이다. 실제 허용차를 반영해 조정한다. 기동 간격은 최소 20/30/50/30 ms, 정상 차단은 30/20/20 ms다. 1 ms 감시가 잡지 못하는 짧은 피크와 USB 돌입전류는 독립 계측기로 기록한다.

[핀과 신호 검증](../../TEST.md) · [STM32F072 자료](https://www.st.com/en/microcontrollers-microprocessors/stm32f072cb.html)
