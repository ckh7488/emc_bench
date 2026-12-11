/* ============================================================================
 * sample-isn.js — 통합 이더넷 통신선 노이즈 측정기 (4쌍·2쌍 전환 · ISN_T8)
 *   1) 기능 블록별 회로 개념도 SVG (window.GUIDE3D_SCHEMATICS)
 *   2) 통합 ISN_T8 제품 3D 모델 (window.GUIDE3D_PRODUCTS)
 *   3) 이더넷 통신선 노이즈 측정 사용 장면 3D (window.GUIDE3D_SCENES)
 *
 * Units: 1 Three.js unit = 10 mm (145 mm = 14.5, 100 mm = 10.0, PCB 1.6 mm = 0.16)
 * Metal reference plate top: y = 0, board bottom: y = 0.8 (8 mm standoffs), top: y = 0.96
 * ============================================================================ */
(function () {
  "use strict";

  window.GUIDE3D_PRODUCTS = window.GUIDE3D_PRODUCTS || [];
  window.GUIDE3D_SCENES = window.GUIDE3D_SCENES || [];
  window.GUIDE3D_SCHEMATICS = window.GUIDE3D_SCHEMATICS || {};

  /* --------------------------------------------------------------------------
   * 1. Functional Block SVG Schematics (ATLAS palette, 440 x 210)
   * -------------------------------------------------------------------------- */
  window.GUIDE3D_SCHEMATICS["isn-connectors"] = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 210" width="100%" height="auto" role="img" aria-label="양단 접속 단자 및 대칭 0옴 선택 링크 블록 회로 개념도">',
    '  <rect x="0" y="0" width="440" height="210" rx="8" fill="#ffffff" stroke="#d9e1e4" stroke-width="1.2"/>',
    '  <text x="14" y="20" font-size="11.2" font-weight="700" fill="#172e33" font-family="system-ui, -apple-system, sans-serif">양단 접속 단자 및 대칭 0 Ω 선택 링크 (4쌍 · 8선 통합)</text>',
    '  <text x="426" y="20" text-anchor="end" font-size="9" fill="#5f737b" font-family="system-ui, sans-serif">랜선 · 8선 나사 단자 · 실드</text>',

    '  <!-- Left EUT bay -->',
    '  <rect x="14" y="30" width="130" height="138" rx="6" fill="#eaf4f1" stroke="#197d71" stroke-width="1.4"/>',
    '  <text x="79" y="46" text-anchor="middle" font-size="10" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">시험 대상 측 (왼쪽)</text>',
    '  <rect x="22" y="54" width="114" height="30" rx="4" fill="#ffffff" stroke="#197d71" stroke-width="1"/>',
    '  <text x="79" y="67" text-anchor="middle" font-size="9.2" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">차폐 랜 포트 (RJ45)</text>',
    '  <text x="79" y="79" text-anchor="middle" font-size="8.2" fill="#5f737b" font-family="system-ui, sans-serif">1기가(4쌍)·100메가(2쌍)</text>',
    '  <rect x="22" y="90" width="114" height="30" rx="4" fill="#ffffff" stroke="#197d71" stroke-width="1"/>',
    '  <text x="79" y="103" text-anchor="middle" font-size="9.2" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">4극 나사 단자대 ×2 (8선)</text>',
    '  <text x="79" y="115" text-anchor="middle" font-size="8.2" fill="#5f737b" font-family="system-ui, sans-serif">직접 배선 (3.5 mm 간격)</text>',
    '  <rect x="22" y="126" width="114" height="34" rx="4" fill="#ffffff" stroke="#5f737b" stroke-width="1"/>',
    '  <text x="79" y="140" text-anchor="middle" font-size="9.2" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">2극 실드 단자</text>',
    '  <text x="79" y="152" text-anchor="middle" font-size="8.2" fill="#5f737b" font-family="system-ui, sans-serif">케이블 차폐선 (5.08 mm)</text>',

    '  <!-- Center selector links & signal path -->',
    '  <line x1="136" y1="69" x2="162" y2="69" stroke="#172e33" stroke-width="1.6"/>',
    '  <line x1="136" y1="105" x2="162" y2="105" stroke="#5f737b" stroke-width="1.4" stroke-dasharray="3 2"/>',
    '  <rect x="162" y="56" width="46" height="60" rx="4" fill="#fdf4ec" stroke="#cf752d" stroke-width="1.2" stroke-dasharray="4 2"/>',
    '  <text x="185" y="72" text-anchor="middle" font-size="8.6" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">대칭 0 Ω</text>',
    '  <text x="185" y="84" text-anchor="middle" font-size="8" fill="#172e33" font-family="system-ui, sans-serif">선택 링크</text>',
    '  <text x="185" y="96" text-anchor="middle" font-size="7.6" fill="#5f737b" font-family="system-ui, sans-serif">8선 중</text>',
    '  <text x="185" y="107" text-anchor="middle" font-size="7.6" fill="#5f737b" font-family="system-ui, sans-serif">한쪽만 연결</text>',

    '  <line x1="208" y1="86" x2="232" y2="86" stroke="#197d71" stroke-width="2"/>',
    '  <rect x="232" y="56" width="46" height="60" rx="4" fill="#fdf4ec" stroke="#cf752d" stroke-width="1.2" stroke-dasharray="4 2"/>',
    '  <text x="255" y="72" text-anchor="middle" font-size="8.6" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">대칭 0 Ω</text>',
    '  <text x="255" y="84" text-anchor="middle" font-size="8" fill="#172e33" font-family="system-ui, sans-serif">선택 링크</text>',
    '  <text x="255" y="96" text-anchor="middle" font-size="7.6" fill="#5f737b" font-family="system-ui, sans-serif">8선 중</text>',
    '  <text x="255" y="107" text-anchor="middle" font-size="7.6" fill="#5f737b" font-family="system-ui, sans-serif">한쪽만 연결</text>',
    '  <line x1="278" y1="69" x2="304" y2="69" stroke="#172e33" stroke-width="1.6"/>',
    '  <line x1="278" y1="105" x2="304" y2="105" stroke="#5f737b" stroke-width="1.4" stroke-dasharray="3 2"/>',

    '  <!-- Center branch down to measurement network & shield path -->',
    '  <line x1="220" y1="86" x2="220" y2="128" stroke="#197d71" stroke-width="1.6"/>',
    '  <polygon points="216,125 224,125 220,132" fill="#197d71"/>',
    '  <rect x="158" y="132" width="124" height="30" rx="4" fill="#172e33"/>',
    '  <text x="220" y="144" text-anchor="middle" font-size="8.5" font-weight="700" fill="#ffffff" font-family="system-ui, sans-serif">150 Ω 분배망 · 4쌍/2쌍</text>',
    '  <text x="220" y="156" text-anchor="middle" font-size="7.6" fill="#eaf4f1" font-family="system-ui, sans-serif">8선 공통모드 분기 · 초크 4쌍</text>',

    '  <!-- Shield bridge -->',
    '  <line x1="136" y1="145" x2="158" y2="145" stroke="#5f737b" stroke-width="1.2" stroke-dasharray="2 2"/>',
    '  <line x1="282" y1="145" x2="304" y2="145" stroke="#5f737b" stroke-width="1.2" stroke-dasharray="2 2"/>',

    '  <!-- Right AE bay -->',
    '  <rect x="296" y="30" width="130" height="138" rx="6" fill="#eaf4f1" stroke="#197d71" stroke-width="1.4"/>',
    '  <text x="361" y="46" text-anchor="middle" font-size="10" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">보조 장비 측 (오른쪽)</text>',
    '  <rect x="304" y="54" width="114" height="30" rx="4" fill="#ffffff" stroke="#197d71" stroke-width="1"/>',
    '  <text x="361" y="67" text-anchor="middle" font-size="9.2" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">차폐 랜 포트 (RJ45)</text>',
    '  <text x="361" y="79" text-anchor="middle" font-size="8.2" fill="#5f737b" font-family="system-ui, sans-serif">제어반 PC · 스위치 연결</text>',
    '  <rect x="304" y="90" width="114" height="30" rx="4" fill="#ffffff" stroke="#197d71" stroke-width="1"/>',
    '  <text x="361" y="103" text-anchor="middle" font-size="9.2" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">4극 나사 단자대 ×2 (8선)</text>',
    '  <text x="361" y="115" text-anchor="middle" font-size="8.2" fill="#5f737b" font-family="system-ui, sans-serif">직접 배선 (3.5 mm 간격)</text>',
    '  <rect x="304" y="126" width="114" height="34" rx="4" fill="#ffffff" stroke="#5f737b" stroke-width="1"/>',
    '  <text x="361" y="140" text-anchor="middle" font-size="9.2" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">2극 실드 단자</text>',
    '  <text x="361" y="152" text-anchor="middle" font-size="8.2" fill="#5f737b" font-family="system-ui, sans-serif">보조 장비 차폐선</text>',

    '  <!-- Bottom warning -->',
    '  <rect x="14" y="176" width="412" height="24" rx="4" fill="#fdf4ec" stroke="#cf752d" stroke-width="1.3"/>',
    '  <text x="220" y="192" text-anchor="middle" font-size="9.8" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">주의: 이더넷 전원 공급(PoE) 금지 — 데이터 신호만 연결하세요</text>',
    '</svg>'
  ].join("\n");

  window.GUIDE3D_SCHEMATICS["isn-network"] = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 210" width="100%" height="auto" role="img" aria-label="150옴 저항망 및 4쌍 2쌍 PC 전환 블록 회로 개념도">',
    '  <rect x="0" y="0" width="440" height="210" rx="8" fill="#ffffff" stroke="#d9e1e4" stroke-width="1.2"/>',
    '  <text x="14" y="19" font-size="11" font-weight="700" fill="#172e33" font-family="system-ui, -apple-system, sans-serif">150 Ω 저항망 + 4쌍·2쌍 PC 전환 (소형 2극 릴레이 ×4)</text>',
    '  <text x="426" y="19" text-anchor="end" font-size="8.6" fill="#5f737b" font-family="system-ui, sans-serif">402 Ω ×16 + 100 nF ×8</text>',

    '  <!-- Left Panel: 4-Pair Mode (1G) -->',
    '  <rect x="12" y="27" width="204" height="134" rx="6" fill="#eaf4f1" stroke="#197d71" stroke-width="1.3"/>',
    '  <rect x="18" y="33" width="192" height="18" rx="3" fill="#197d71"/>',
    '  <text x="114" y="45" text-anchor="middle" font-size="8.8" font-weight="700" fill="#ffffff" font-family="system-ui, sans-serif">4쌍 모드 (1기가 · 릴레이 ON)</text>',

    '  <!-- 4P Pair 1 & 2 row -->',
    '  <text x="20" y="70" font-size="8.2" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">쌍 1·2</text>',
    '  <text x="20" y="80" font-size="7.4" fill="#5f737b" font-family="system-ui, sans-serif">(4선)</text>',
    '  <line x1="47" y1="71" x2="55" y2="71" stroke="#172e33" stroke-width="1.3"/>',
    '  <rect x="55" y="64" width="32" height="14" rx="2" fill="#ffffff" stroke="#197d71"/>',
    '  <text x="71" y="74" text-anchor="middle" font-size="7.4" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">402 Ω</text>',
    '  <line x1="87" y1="71" x2="94" y2="71" stroke="#172e33" stroke-width="1.3"/>',
    '  <rect x="94" y="64" width="32" height="14" rx="2" fill="#ffffff" stroke="#197d71"/>',
    '  <text x="110" y="74" text-anchor="middle" font-size="7.4" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">402 Ω</text>',
    '  <line x1="126" y1="71" x2="136" y2="71" stroke="#172e33" stroke-width="1.3"/>',
    '  <line x1="136" y1="64" x2="136" y2="78" stroke="#cf752d" stroke-width="1.8"/>',
    '  <line x1="141" y1="64" x2="141" y2="78" stroke="#cf752d" stroke-width="1.8"/>',
    '  <line x1="141" y1="71" x2="162" y2="71" stroke="#197d71" stroke-width="1.6"/>',

    '  <!-- 4P Pair 3 & 4 row -->',
    '  <text x="20" y="106" font-size="8.2" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">쌍 3·4</text>',
    '  <text x="20" y="116" font-size="7.4" fill="#5f737b" font-family="system-ui, sans-serif">(4선)</text>',
    '  <line x1="47" y1="107" x2="55" y2="107" stroke="#172e33" stroke-width="1.3"/>',
    '  <rect x="55" y="100" width="32" height="14" rx="2" fill="#ffffff" stroke="#197d71"/>',
    '  <text x="71" y="110" text-anchor="middle" font-size="7.4" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">402 Ω</text>',
    '  <line x1="87" y1="107" x2="94" y2="107" stroke="#172e33" stroke-width="1.3"/>',
    '  <rect x="94" y="100" width="32" height="14" rx="2" fill="#ffffff" stroke="#197d71"/>',
    '  <text x="110" y="110" text-anchor="middle" font-size="7.4" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">402 Ω</text>',
    '  <line x1="126" y1="107" x2="136" y2="107" stroke="#172e33" stroke-width="1.3"/>',
    '  <line x1="136" y1="100" x2="136" y2="114" stroke="#cf752d" stroke-width="1.8"/>',
    '  <line x1="141" y1="100" x2="141" y2="114" stroke="#cf752d" stroke-width="1.8"/>',
    '  <line x1="141" y1="107" x2="162" y2="107" stroke="#197d71" stroke-width="1.6"/>',

    '  <!-- 4P Summing bus -->',
    '  <line x1="162" y1="71" x2="162" y2="107" stroke="#197d71" stroke-width="2.2"/>',
    '  <circle cx="162" cy="89" r="3.2" fill="#197d71"/>',
    '  <line x1="162" y1="89" x2="173" y2="89" stroke="#197d71" stroke-width="1.8"/>',
    '  <rect x="173" y="72" width="37" height="34" rx="4" fill="#172e33"/>',
    '  <text x="191.5" y="86" text-anchor="middle" font-size="7.6" font-weight="700" fill="#ffffff" font-family="system-ui, sans-serif">50 Ω</text>',
    '  <text x="191.5" y="98" text-anchor="middle" font-size="7.2" fill="#eaf4f1" font-family="system-ui, sans-serif">계측기</text>',

    '  <text x="114" y="135" text-anchor="middle" font-size="8.2" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">8선 × 804 Ω 직렬 → 공통 노드 합산</text>',
    '  <text x="114" y="151" text-anchor="middle" font-size="8.4" font-weight="700" fill="#197d71" font-family="system-ui, sans-serif">(804 ÷ 8) + 50 = 150.5 Ω (약 1/3)</text>',

    '  <!-- Right Panel: 2-Pair Mode (100M / Crane / Default) -->',
    '  <rect x="224" y="27" width="204" height="134" rx="6" fill="#fdf4ec" stroke="#cf752d" stroke-width="1.3"/>',
    '  <rect x="230" y="33" width="192" height="18" rx="3" fill="#cf752d"/>',
    '  <text x="326" y="45" text-anchor="middle" font-size="8.6" font-weight="700" fill="#ffffff" font-family="system-ui, sans-serif">2쌍 모드 (100메가·크레인·무전원 기본)</text>',

    '  <!-- 2P Pair 1 & 2 row (2nd 402R bypassed by relay) -->',
    '  <text x="232" y="70" font-size="8.2" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">쌍 1·2</text>',
    '  <text x="232" y="80" font-size="7.4" fill="#5f737b" font-family="system-ui, sans-serif">(4선)</text>',
    '  <line x1="259" y1="71" x2="267" y2="71" stroke="#172e33" stroke-width="1.3"/>',
    '  <rect x="267" y="64" width="32" height="14" rx="2" fill="#ffffff" stroke="#197d71"/>',
    '  <text x="283" y="74" text-anchor="middle" font-size="7.4" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">402 Ω</text>',
    '  <rect x="306" y="67" width="30" height="11" rx="2" fill="#f4f6f7" stroke="#5f737b" stroke-dasharray="2 2"/>',
    '  <text x="321" y="75" text-anchor="middle" font-size="6.8" fill="#5f737b" font-family="system-ui, sans-serif">402 우회</text>',
    '  <path d="M299,71 L303,58 L340,58 L344,71" fill="none" stroke="#cf752d" stroke-width="1.8"/>',
    '  <line x1="344" y1="71" x2="350" y2="71" stroke="#172e33" stroke-width="1.3"/>',
    '  <line x1="350" y1="64" x2="350" y2="78" stroke="#cf752d" stroke-width="1.8"/>',
    '  <line x1="355" y1="64" x2="355" y2="78" stroke="#cf752d" stroke-width="1.8"/>',
    '  <line x1="355" y1="71" x2="384" y2="71" stroke="#cf752d" stroke-width="1.8"/>',

    '  <!-- 2P Pair 3 & 4 row (disconnected from common node) -->',
    '  <text x="232" y="106" font-size="8.2" font-weight="700" fill="#5f737b" font-family="system-ui, sans-serif">쌍 3·4</text>',
    '  <text x="232" y="116" font-size="7.4" fill="#5f737b" font-family="system-ui, sans-serif">(분리)</text>',
    '  <line x1="259" y1="107" x2="267" y2="107" stroke="#5f737b" stroke-width="1.2"/>',
    '  <rect x="267" y="100" width="32" height="14" rx="2" fill="#f4f6f7" stroke="#5f737b"/>',
    '  <text x="283" y="110" text-anchor="middle" font-size="7.4" fill="#5f737b" font-family="system-ui, sans-serif">402 Ω</text>',
    '  <line x1="299" y1="107" x2="316" y2="107" stroke="#5f737b" stroke-width="1.2"/>',
    '  <circle cx="318" cy="107" r="2.2" fill="#5f737b"/>',
    '  <line x1="319" y1="106" x2="335" y2="97" stroke="#cf752d" stroke-width="1.8"/>',
    '  <circle cx="340" cy="107" r="2.2" fill="#5f737b"/>',
    '  <text x="355" y="110" font-size="7.6" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">공통 노드 분리</text>',

    '  <!-- 2P Receiver box -->',
    '  <rect x="384" y="57" width="38" height="30" rx="4" fill="#172e33"/>',
    '  <text x="403" y="70" text-anchor="middle" font-size="7.6" font-weight="700" fill="#ffffff" font-family="system-ui, sans-serif">50 Ω</text>',
    '  <text x="403" y="81" text-anchor="middle" font-size="7.2" fill="#eaf4f1" font-family="system-ui, sans-serif">계측기</text>',

    '  <text x="326" y="135" text-anchor="middle" font-size="8.2" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">쌍 1·2는 402 Ω 우회 · 쌍 3·4는 분리</text>',
    '  <text x="326" y="151" text-anchor="middle" font-size="8.4" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">(402 ÷ 4) + 50 = 150.5 Ω (약 1/3)</text>',

    '  <!-- Bottom architecture summary -->',
    '  <rect x="12" y="168" width="416" height="34" rx="5" fill="#172e33"/>',
    '  <text x="220" y="182" text-anchor="middle" font-size="8.8" font-weight="700" fill="#ffffff" font-family="system-ui, sans-serif">공통 노드 측(1단 402 Ω 뒤) 소형 2극 신호 릴레이 4개로 전환 (RLY_3 일괄 구동)</text>',
    '  <text x="220" y="195" text-anchor="middle" font-size="8.2" fill="#eaf4f1" font-family="system-ui, sans-serif">두 모드 모두 규격 150 ± 20 Ω · 전압 분배 ≈ 1/3 (9.5 dB) 유지 · 무전원 시 안전 2쌍 기본값</text>',
    '</svg>'
  ].join("\n");

  window.GUIDE3D_SCHEMATICS["isn-choke"] = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 210" width="100%" height="auto" role="img" aria-label="보조 장비 측 4쌍 공통모드 초크 블록 회로 개념도">',
    '  <rect x="0" y="0" width="440" height="210" rx="8" fill="#ffffff" stroke="#d9e1e4" stroke-width="1.2"/>',
    '  <text x="14" y="20" font-size="11.2" font-weight="700" fill="#172e33" font-family="system-ui, -apple-system, sans-serif">보조 장비 측 공통모드 초크 4쌍 (외부 노이즈 차단)</text>',
    '  <text x="426" y="20" text-anchor="end" font-size="9" fill="#5f737b" font-family="system-ui, sans-serif">744272222 (2.2 mH) ×4 + 0 Ω 우회</text>',

    '  <!-- Left side label -->',
    '  <rect x="14" y="34" width="84" height="114" rx="5" fill="#eaf4f1" stroke="#197d71" stroke-width="1.2"/>',
    '  <text x="56" y="82" text-anchor="middle" font-size="9.5" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">시험 대상 ·</text>',
    '  <text x="56" y="96" text-anchor="middle" font-size="9.5" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">150 Ω 분배망</text>',
    '  <text x="56" y="112" text-anchor="middle" font-size="8" fill="#5f737b" font-family="system-ui, sans-serif">4쌍 (8선)</text>',

    '  <!-- Right side label -->',
    '  <rect x="342" y="34" width="84" height="114" rx="5" fill="#f4f6f7" stroke="#5f737b" stroke-width="1.2"/>',
    '  <text x="384" y="82" text-anchor="middle" font-size="9.5" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">보조 장비 측</text>',
    '  <text x="384" y="96" text-anchor="middle" font-size="9" fill="#172e33" font-family="system-ui, sans-serif">(제어반 PC)</text>',
    '  <text x="384" y="112" text-anchor="middle" font-size="8" fill="#cf752d" font-family="system-ui, sans-serif">외부 노이즈 차단</text>',

    '  <!-- Pair 1 -->',
    '  <rect x="116" y="32" width="208" height="25" rx="4" fill="#eaf4f1" stroke="#197d71" stroke-width="1.2"/>',
    '  <line x1="98" y1="40" x2="140" y2="40" stroke="#172e33" stroke-width="1.3"/>',
    '  <line x1="98" y1="50" x2="140" y2="50" stroke="#172e33" stroke-width="1.3"/>',
    '  <path d="M140,40 q5,-6 10,0 q5,-6 10,0 q5,-6 10,0 q5,-6 10,0" fill="none" stroke="#197d71" stroke-width="1.5"/>',
    '  <line x1="142" y1="45" x2="178" y2="45" stroke="#5f737b" stroke-width="1.1"/>',
    '  <path d="M140,50 q5,6 10,0 q5,6 10,0 q5,6 10,0 q5,6 10,0" fill="none" stroke="#197d71" stroke-width="1.5"/>',
    '  <line x1="180" y1="40" x2="342" y2="40" stroke="#172e33" stroke-width="1.3"/>',
    '  <line x1="180" y1="50" x2="342" y2="50" stroke="#172e33" stroke-width="1.3"/>',
    '  <text x="255" y="48" text-anchor="middle" font-size="8.2" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">쌍 1 (100M/1G) · 2.2 mH</text>',

    '  <!-- Pair 2 -->',
    '  <rect x="116" y="62" width="208" height="25" rx="4" fill="#eaf4f1" stroke="#197d71" stroke-width="1.2"/>',
    '  <line x1="98" y1="70" x2="140" y2="70" stroke="#172e33" stroke-width="1.3"/>',
    '  <line x1="98" y1="80" x2="140" y2="80" stroke="#172e33" stroke-width="1.3"/>',
    '  <path d="M140,70 q5,-6 10,0 q5,-6 10,0 q5,-6 10,0 q5,-6 10,0" fill="none" stroke="#197d71" stroke-width="1.5"/>',
    '  <line x1="142" y1="75" x2="178" y2="75" stroke="#5f737b" stroke-width="1.1"/>',
    '  <path d="M140,80 q5,6 10,0 q5,6 10,0 q5,6 10,0 q5,6 10,0" fill="none" stroke="#197d71" stroke-width="1.5"/>',
    '  <line x1="180" y1="70" x2="342" y2="70" stroke="#172e33" stroke-width="1.3"/>',
    '  <line x1="180" y1="80" x2="342" y2="80" stroke="#172e33" stroke-width="1.3"/>',
    '  <text x="255" y="78" text-anchor="middle" font-size="8.2" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">쌍 2 (100M/1G) · 2.2 mH</text>',

    '  <!-- Pair 3 -->',
    '  <rect x="116" y="92" width="208" height="25" rx="4" fill="#f4f6f7" stroke="#197d71" stroke-width="1.2"/>',
    '  <line x1="98" y1="100" x2="140" y2="100" stroke="#172e33" stroke-width="1.3"/>',
    '  <line x1="98" y1="110" x2="140" y2="110" stroke="#172e33" stroke-width="1.3"/>',
    '  <path d="M140,100 q5,-6 10,0 q5,-6 10,0 q5,-6 10,0 q5,-6 10,0" fill="none" stroke="#197d71" stroke-width="1.5"/>',
    '  <line x1="142" y1="105" x2="178" y2="105" stroke="#5f737b" stroke-width="1.1"/>',
    '  <path d="M140,110 q5,6 10,0 q5,6 10,0 q5,6 10,0 q5,6 10,0" fill="none" stroke="#197d71" stroke-width="1.5"/>',
    '  <line x1="180" y1="100" x2="342" y2="100" stroke="#172e33" stroke-width="1.3"/>',
    '  <line x1="180" y1="110" x2="342" y2="110" stroke="#172e33" stroke-width="1.3"/>',
    '  <text x="255" y="108" text-anchor="middle" font-size="8.2" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">쌍 3 (1기가 확장) · 2.2 mH</text>',

    '  <!-- Pair 4 -->',
    '  <rect x="116" y="122" width="208" height="25" rx="4" fill="#f4f6f7" stroke="#197d71" stroke-width="1.2"/>',
    '  <line x1="98" y1="130" x2="140" y2="130" stroke="#172e33" stroke-width="1.3"/>',
    '  <line x1="98" y1="140" x2="140" y2="140" stroke="#172e33" stroke-width="1.3"/>',
    '  <path d="M140,130 q5,-6 10,0 q5,-6 10,0 q5,-6 10,0 q5,-6 10,0" fill="none" stroke="#197d71" stroke-width="1.5"/>',
    '  <line x1="142" y1="135" x2="178" y2="135" stroke="#5f737b" stroke-width="1.1"/>',
    '  <path d="M140,140 q5,6 10,0 q5,6 10,0 q5,6 10,0 q5,6 10,0" fill="none" stroke="#197d71" stroke-width="1.5"/>',
    '  <line x1="180" y1="130" x2="342" y2="130" stroke="#172e33" stroke-width="1.3"/>',
    '  <line x1="180" y1="140" x2="342" y2="140" stroke="#172e33" stroke-width="1.3"/>',
    '  <text x="255" y="138" text-anchor="middle" font-size="8.2" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">쌍 4 (1기가 확장) · 2.2 mH</text>',

    '  <!-- Bypass dashed option + effect legend -->',
    '  <rect x="14" y="156" width="212" height="44" rx="5" fill="#fdf4ec" stroke="#cf752d" stroke-width="1.2" stroke-dasharray="4 2"/>',
    '  <text x="120" y="174" text-anchor="middle" font-size="9.2" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">비교 시험용 0 Ω 우회 자리 (8선)</text>',
    '  <text x="120" y="190" text-anchor="middle" font-size="8.2" fill="#5f737b" font-family="system-ui, sans-serif">평소 미실장 · 초크 유무 차단 효과 비교 시 장착</text>',

    '  <rect x="234" y="156" width="192" height="44" rx="5" fill="#172e33"/>',
    '  <text x="330" y="174" text-anchor="middle" font-size="8.8" font-weight="700" fill="#eaf4f1" font-family="system-ui, sans-serif">통신 신호(차동): 4쌍 모두 통과 ✓</text>',
    '  <text x="330" y="190" text-anchor="middle" font-size="8.8" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">외부 노이즈(공통): 높게 차단 ✕</text>',
    '</svg>'
  ].join("\n");

  window.GUIDE3D_SCHEMATICS["isn-shield-relay"] = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 210" width="100%" height="auto" role="img" aria-label="데이터선 및 실드 모드 전환 블록 회로 개념도">',
    '  <rect x="0" y="0" width="440" height="210" rx="8" fill="#ffffff" stroke="#d9e1e4" stroke-width="1.2"/>',
    '  <text x="14" y="20" font-size="11.2" font-weight="700" fill="#172e33" font-family="system-ui, -apple-system, sans-serif">데이터선 · 실드 모드 전환 (고주파 릴레이 ×2)</text>',
    '  <text x="426" y="20" text-anchor="end" font-size="9" fill="#5f737b" font-family="system-ui, sans-serif">CTRL_2 PC 전환 · 미선택 50 Ω 종단</text>',

    '  <!-- Input 1: Data line common node -->',
    '  <rect x="14" y="36" width="134" height="36" rx="5" fill="#eaf4f1" stroke="#197d71" stroke-width="1.3"/>',
    '  <text x="81" y="51" text-anchor="middle" font-size="9.2" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">데이터선 공통 노드</text>',
    '  <text x="81" y="64" text-anchor="middle" font-size="8" fill="#197d71" font-family="system-ui, sans-serif">4쌍·2쌍 분배망 (100.5 Ω)</text>',
    '  <line x1="148" y1="54" x2="188" y2="54" stroke="#197d71" stroke-width="2"/>',

    '  <!-- Input 2: Shield terminal + 200 ohm x2 parallel -->',
    '  <rect x="14" y="92" width="76" height="48" rx="5" fill="#f4f6f7" stroke="#5f737b" stroke-width="1.2"/>',
    '  <text x="52" y="113" text-anchor="middle" font-size="9.2" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">케이블</text>',
    '  <text x="52" y="126" text-anchor="middle" font-size="9.2" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">실드 단자</text>',
    '  <line x1="90" y1="116" x2="104" y2="116" stroke="#172e33" stroke-width="1.5"/>',
    '  <line x1="104" y1="102" x2="104" y2="130" stroke="#172e33" stroke-width="1.5"/>',
    '  <rect x="108" y="95" width="58" height="14" rx="2" fill="#fdf4ec" stroke="#cf752d" stroke-width="1.1"/>',
    '  <text x="137" y="105" text-anchor="middle" font-size="7.8" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">200 Ω 2 W</text>',
    '  <rect x="108" y="123" width="58" height="14" rx="2" fill="#fdf4ec" stroke="#cf752d" stroke-width="1.1"/>',
    '  <text x="137" y="133" text-anchor="middle" font-size="7.8" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">200 Ω 2 W</text>',
    '  <line x1="166" y1="102" x2="174" y2="102" stroke="#172e33" stroke-width="1.5"/>',
    '  <line x1="166" y1="130" x2="174" y2="130" stroke="#172e33" stroke-width="1.5"/>',
    '  <line x1="174" y1="102" x2="174" y2="130" stroke="#172e33" stroke-width="1.5"/>',
    '  <line x1="174" y1="116" x2="188" y2="116" stroke="#cf752d" stroke-width="2"/>',
    '  <text x="137" y="151" text-anchor="middle" font-size="8.2" font-weight="600" fill="#cf752d" font-family="system-ui, sans-serif">병렬 결합 = 100 Ω (2512)</text>',

    '  <!-- Relay switch block -->',
    '  <rect x="188" y="36" width="114" height="106" rx="6" fill="#ffffff" stroke="#172e33" stroke-width="1.6"/>',
    '  <text x="245" y="52" text-anchor="middle" font-size="9.5" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">고주파 릴레이 ×2</text>',
    '  <text x="245" y="64" text-anchor="middle" font-size="8" fill="#5f737b" font-family="system-ui, sans-serif">(G6K-2F-RF)</text>',
    '  <circle cx="204" cy="76" r="3" fill="#197d71"/>',
    '  <circle cx="204" cy="116" r="3" fill="#cf752d"/>',
    '  <circle cx="284" cy="84" r="3.5" fill="#172e33"/>',
    '  <line x1="204" y1="76" x2="284" y2="84" stroke="#197d71" stroke-width="2.2"/>',
    '  <line x1="204" y1="116" x2="278" y2="116" stroke="#5f737b" stroke-width="1.4" stroke-dasharray="3 2"/>',
    '  <text x="245" y="102" text-anchor="middle" font-size="8" font-weight="600" fill="#197d71" font-family="system-ui, sans-serif">선택 경로 → 출력</text>',
    '  <text x="245" y="131" text-anchor="middle" font-size="8" fill="#5f737b" font-family="system-ui, sans-serif">미선택 → 50 Ω 종단</text>',

    '  <!-- Output SMA + Termination -->',
    '  <line x1="302" y1="84" x2="326" y2="84" stroke="#172e33" stroke-width="2"/>',
    '  <polygon points="322,80 322,88 330,84" fill="#172e33"/>',
    '  <rect x="330" y="54" width="96" height="52" rx="6" fill="#172e33"/>',
    '  <text x="378" y="75" text-anchor="middle" font-size="9.5" font-weight="700" fill="#ffffff" font-family="system-ui, sans-serif">측정 포트</text>',
    '  <text x="378" y="90" text-anchor="middle" font-size="8.8" fill="#eaf4f1" font-family="system-ui, sans-serif">50 Ω 동축 (SMA)</text>',

    '  <line x1="302" y1="124" x2="330" y2="124" stroke="#5f737b" stroke-width="1.4"/>',
    '  <rect x="330" y="114" width="96" height="24" rx="4" fill="#eaf4f1" stroke="#5f737b" stroke-width="1"/>',
    '  <text x="378" y="129" text-anchor="middle" font-size="8.5" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">50 Ω 안전 종단</text>',

    '  <!-- Bottom control & safety banner -->',
    '  <rect x="14" y="162" width="412" height="38" rx="5" fill="#fdf4ec" stroke="#cf752d" stroke-width="1.3"/>',
    '  <text x="220" y="178" text-anchor="middle" font-size="9.2" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">USB 제어 보드(CTRL_2 · 12핀)로 데이터선/실드와 4쌍/2쌍 모드 함께 제어</text>',
    '  <text x="220" y="193" text-anchor="middle" font-size="8.8" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">주의: 반드시 고주파 신호가 꺼진 상태에서만 모드를 전환하세요</text>',
    '</svg>'
  ].join("\n");

  /* --------------------------------------------------------------------------
   * Internal 3D helpers (pure Three.js r147 + PARTS contract)
   * -------------------------------------------------------------------------- */
  function addCopperTrace(THREE, parent, x1, z1, x2, z2, topY, widthMm, colorHex) {
    var dx = x2 - x1;
    var dz = z2 - z1;
    var len = Math.sqrt(dx * dx + dz * dz);
    if (len < 0.001) return null;
    var w = (widthMm || 0.8) / 10;
    var geom = new THREE.BoxGeometry(len, 0.014, w);
    var mat = new THREE.MeshStandardMaterial({
      color: colorHex || 0xcfa452,
      metalness: 0.72,
      roughness: 0.32
    });
    var mesh = new THREE.Mesh(geom, mat);
    mesh.position.set((x1 + x2) / 2, topY + 0.009, (z1 + z2) / 2);
    mesh.rotation.y = -Math.atan2(dz, dx);
    parent.add(mesh);
    return mesh;
  }

  function createPinHeader2x6(THREE) {
    var grp = new THREE.Group();
    var bodyMat = new THREE.MeshStandardMaterial({
      color: 0x1e2428,
      roughness: 0.55,
      metalness: 0.1
    });
    var pinMat = new THREE.MeshStandardMaterial({
      color: 0xd4af37,
      metalness: 0.88,
      roughness: 0.22
    });
    // 2x6 2.54 mm shrouded header (17.8 x 6.4 x 5.8 mm)
    var housing = new THREE.Mesh(new THREE.BoxGeometry(1.78, 0.58, 0.64), bodyMat);
    housing.position.y = 0.29;
    grp.add(housing);

    var slot = new THREE.Mesh(
      new THREE.BoxGeometry(1.58, 0.34, 0.46),
      new THREE.MeshStandardMaterial({ color: 0x101315, roughness: 0.8 })
    );
    slot.position.y = 0.44;
    grp.add(slot);

    var pinGeom = new THREE.BoxGeometry(0.064, 0.52, 0.064);
    for (var col = 0; col < 6; col++) {
      for (var row = 0; row < 2; row++) {
        var pin = new THREE.Mesh(pinGeom, pinMat);
        pin.position.set(-0.635 + col * 0.254, 0.36, -0.127 + row * 0.254);
        grp.add(pin);
      }
    }
    return grp;
  }

  function createUsbCReceptacle(THREE) {
    var grp = new THREE.Group();
    var shell = new THREE.Mesh(
      new THREE.BoxGeometry(0.90, 0.34, 0.74),
      new THREE.MeshStandardMaterial({ color: 0xc5ccd2, metalness: 0.85, roughness: 0.28 })
    );
    shell.position.y = 0.17;
    grp.add(shell);

    var port = new THREE.Mesh(
      new THREE.BoxGeometry(0.10, 0.20, 0.52),
      new THREE.MeshStandardMaterial({ color: 0x111518, roughness: 0.85 })
    );
    port.position.set(0.42, 0.17, 0);
    grp.add(port);
    return grp;
  }

  function makeLabelTexture(THREE, w, h, drawFn) {
    if (typeof document === "undefined") return null;
    var c = document.createElement("canvas");
    c.width = w;
    c.height = h;
    var ctx = c.getContext && c.getContext("2d");
    if (!ctx) return null;
    drawFn(ctx, w, h);
    var tex = new THREE.CanvasTexture(c);
    if (THREE.sRGBEncoding) tex.encoding = THREE.sRGBEncoding;
    tex.userData = { disposable: true };
    tex.needsUpdate = true;
    return tex;
  }

  /* High-performance measurement desktop PC (dark tower + widescreen monitor) */
  function createMeasurementDesktopPC(THREE) {
    var grp = new THREE.Group();
    grp.name = "measurement-desktop-pc";

    var darkTowerMat = new THREE.MeshStandardMaterial({ color: 0x1a2228, roughness: 0.42, metalness: 0.45 });
    var bezelMat = new THREE.MeshStandardMaterial({ color: 0x13191d, roughness: 0.48, metalness: 0.35 });
    var accentMat = new THREE.MeshStandardMaterial({ color: 0x197d71, emissive: 0x0e4f47, emissiveIntensity: 0.55, roughness: 0.3 });
    var metalStandMat = new THREE.MeshStandardMaterial({ color: 0x3b474f, metalness: 0.75, roughness: 0.32 });
    var ventMat = new THREE.MeshStandardMaterial({ color: 0x0e1316, roughness: 0.85, metalness: 0.15 });
    var portMetalMat = new THREE.MeshStandardMaterial({ color: 0xc2cbd1, metalness: 0.85, roughness: 0.25 });

    // Left half: Dark high-performance desktop tower (local x = -4.2, 3.8 x 8.4 x 7.4)
    var tower = new THREE.Group();
    var chassis = new THREE.Mesh(new THREE.BoxGeometry(3.8, 8.2, 7.4), darkTowerMat);
    chassis.position.y = 4.3;
    tower.add(chassis);

    // Rubber feet under tower
    var footGeom = new THREE.CylinderGeometry(0.28, 0.32, 0.20, 12);
    var footMat = new THREE.MeshStandardMaterial({ color: 0x0f1214, roughness: 0.9 });
    [[-1.4, -3.1], [1.4, -3.1], [-1.4, 3.1], [1.4, 3.1]].forEach(function (f) {
      var ft = new THREE.Mesh(footGeom, footMat);
      ft.position.set(f[0], 0.10, f[1]);
      tower.add(ft);
    });

    // Front airflow mesh grill + teal vertical accent bar + power LED
    var frontGrill = new THREE.Mesh(new THREE.BoxGeometry(2.7, 5.2, 0.12), ventMat);
    frontGrill.position.set(0.2, 3.8, 3.71);
    tower.add(frontGrill);

    var accentStrip = new THREE.Mesh(new THREE.BoxGeometry(0.18, 7.4, 0.14), accentMat);
    accentStrip.position.set(-1.55, 4.3, 3.71);
    tower.add(accentStrip);

    var pwrLed = new THREE.Mesh(
      new THREE.SphereGeometry(0.12, 12, 10),
      new THREE.MeshStandardMaterial({ color: 0x66d9c0, emissive: 0x38b29a, emissiveIntensity: 1.0 })
    );
    pwrLed.position.set(1.3, 7.7, 3.72);
    tower.add(pwrLed);

    // Front-bottom USB port block (LibreVNA USB cable connects here)
    var usbFront = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.32, 0.18), portMetalMat);
    usbFront.position.set(0.5, 1.4, 3.72);
    tower.add(usbFront);

    // Left-side USB port block (CTRL_2 USB cable connects here)
    var usbSide = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.34, 0.80), portMetalMat);
    usbSide.position.set(-1.92, 1.5, -2.2);
    tower.add(usbSide);

    tower.position.set(-4.2, 0, 0.0);
    grp.add(tower);

    // Right half: Widescreen monitor (local x = +2.6, angled slightly toward viewer)
    var mon = new THREE.Group();
    var base = new THREE.Mesh(new THREE.BoxGeometry(3.8, 0.18, 2.4), metalStandMat);
    base.position.set(0, 0.09, 0);
    mon.add(base);

    var neck = new THREE.Mesh(new THREE.BoxGeometry(0.75, 2.6, 0.45), metalStandMat);
    neck.position.set(0, 1.4, -0.55);
    mon.add(neck);

    var frame = new THREE.Mesh(new THREE.BoxGeometry(8.8, 5.2, 0.36), bezelMat);
    frame.position.set(0, 4.7, -0.2);
    mon.add(frame);

    var screenTex = makeLabelTexture(THREE, 512, 300, function (ctx, w, h) {
      ctx.fillStyle = "#102026";
      ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = "#197d71";
      ctx.fillRect(0, 0, w, 40);
      ctx.fillStyle = "#ffffff";
      ctx.font = "700 22px 'Malgun Gothic', sans-serif";
      ctx.fillText("측정용 고성능 데스크톱 PC", 18, 28);
      // Simple spectrum grid box
      ctx.strokeStyle = "rgba(102,217,192,0.35)";
      ctx.lineWidth = 2;
      ctx.strokeRect(18, 56, 300, 165);
      ctx.strokeStyle = "rgba(102,217,192,0.14)";
      ctx.lineWidth = 1;
      for (var gx = 1; gx < 6; gx++) {
        ctx.beginPath();
        ctx.moveTo(18 + gx * 50, 56);
        ctx.lineTo(18 + gx * 50, 221);
        ctx.stroke();
      }
      for (var gy = 1; gy < 4; gy++) {
        ctx.beginPath();
        ctx.moveTo(18, 56 + gy * 41);
        ctx.lineTo(318, 56 + gy * 41);
        ctx.stroke();
      }
      ctx.fillStyle = "#eaf4f1";
      ctx.font = "600 17px 'Malgun Gothic', sans-serif";
      ctx.fillText("LibreVNA USB 제어", 336, 92);
      ctx.fillStyle = "#66d9c0";
      ctx.fillText("● 스펙트럼 수집", 336, 120);
      ctx.fillStyle = "#eaf4f1";
      ctx.fillText("CTRL_2 USB 제어", 336, 166);
      ctx.fillStyle = "#edaa65";
      ctx.fillText("● 2쌍 · 데이터선", 336, 194);
      ctx.fillStyle = "rgba(234,244,241,0.75)";
      ctx.font = "500 15px 'Malgun Gothic', sans-serif";
      ctx.fillText("측정값 없음 (화면 예시) — USB 2가닥 동시 제어", 18, 260);
    });
    var screenMat = screenTex
      ? new THREE.MeshStandardMaterial({ map: screenTex, roughness: 0.35, metalness: 0.05 })
      : new THREE.MeshStandardMaterial({ color: 0x16323a, roughness: 0.35 });
    var screen = new THREE.Mesh(new THREE.PlaneGeometry(8.3, 4.7), screenMat);
    screen.position.set(0, 4.7, -0.01);
    mon.add(screen);

    mon.position.set(2.6, 0, -0.4);
    mon.rotation.y = -0.14;
    grp.add(mon);

    return grp;
  }

  /* Distinct industrial grey steel Crane Control Panel PC cabinet (EUT / crane side) */
  function createCraneControlPanelPC(THREE) {
    var grp = new THREE.Group();
    grp.name = "crane-control-panel-pc";

    var steelGrey = new THREE.MeshStandardMaterial({ color: 0xb6bec4, roughness: 0.45, metalness: 0.55 });
    var trimGrey = new THREE.MeshStandardMaterial({ color: 0x8d979f, roughness: 0.52, metalness: 0.5 });
    var darkHandle = new THREE.MeshStandardMaterial({ color: 0x20262b, roughness: 0.55, metalness: 0.25 });
    var glandMat = new THREE.MeshStandardMaterial({ color: 0x67727a, metalness: 0.72, roughness: 0.35 });

    // Plinth base (10.0 x 0.6 x 7.6)
    var plinth = new THREE.Mesh(new THREE.BoxGeometry(9.8, 0.6, 7.4), darkHandle);
    plinth.position.y = 0.3;
    grp.add(plinth);

    // Tall industrial steel cabinet body (10.0 x 10.6 x 7.6)
    var body = new THREE.Mesh(new THREE.BoxGeometry(10.0, 10.6, 7.6), steelGrey);
    body.position.y = 5.9;
    grp.add(body);

    // Recessed front cabinet door panel
    var door = new THREE.Mesh(new THREE.BoxGeometry(9.1, 9.6, 0.24), trimGrey);
    door.position.set(0, 5.9, 3.82);
    grp.add(door);

    // Cabinet door hinges (left) + quarter-turn latch handle (right)
    [2.6, 9.2].forEach(function (hy) {
      var hinge = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.85, 0.32), darkHandle);
      hinge.position.set(-4.65, hy, 3.84);
      grp.add(hinge);
    });
    var latch = new THREE.Mesh(new THREE.BoxGeometry(0.45, 1.5, 0.38), darkHandle);
    latch.position.set(3.95, 5.8, 3.96);
    grp.add(latch);

    // Top-right industrial pilot lamps (green run + amber alert)
    var lampG = new THREE.Mesh(
      new THREE.CylinderGeometry(0.24, 0.24, 0.25, 14),
      new THREE.MeshStandardMaterial({ color: 0x2ec46a, emissive: 0x16783d, emissiveIntensity: 0.8 })
    );
    lampG.rotation.x = Math.PI / 2;
    lampG.position.set(2.4, 9.5, 3.98);
    grp.add(lampG);

    var lampA = new THREE.Mesh(
      new THREE.CylinderGeometry(0.24, 0.24, 0.25, 14),
      new THREE.MeshStandardMaterial({ color: 0xe68a2e, emissive: 0x7c4610, emissiveIntensity: 0.7 })
    );
    lampA.rotation.x = Math.PI / 2;
    lampA.position.set(3.2, 9.5, 3.98);
    grp.add(lampA);

    // Front nameplate decal
    var plateTex = makeLabelTexture(THREE, 384, 240, function (ctx, w, h) {
      ctx.fillStyle = "#dde3e7";
      ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = "#48565f";
      ctx.lineWidth = 6;
      ctx.strokeRect(6, 6, w - 12, h - 12);
      ctx.fillStyle = "#172e33";
      ctx.fillRect(14, 16, w - 28, 46);
      ctx.fillStyle = "#ffffff";
      ctx.font = "700 24px 'Malgun Gothic', sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("크레인 제어반 PC", w / 2, 47);
      ctx.fillStyle = "#172e33";
      ctx.font = "700 20px 'Malgun Gothic', sans-serif";
      ctx.fillText("충돌방지 제어 시스템", w / 2, 102);
      ctx.fillStyle = "#cf752d";
      ctx.font = "700 18px 'Malgun Gothic', sans-serif";
      ctx.fillText("시험 대상 측 (PoE 꺼짐 확인)", w / 2, 144);
      ctx.fillStyle = "#5f737b";
      ctx.font = "500 16px 'Malgun Gothic', sans-serif";
      ctx.fillText("산업용 스틸 제어함 · 형태 예시", w / 2, 200);
    });
    var plateMat = plateTex
      ? new THREE.MeshStandardMaterial({ map: plateTex, roughness: 0.45, metalness: 0.1 })
      : new THREE.MeshStandardMaterial({ color: 0xd9e1e4, roughness: 0.5 });
    var plateMesh = new THREE.Mesh(new THREE.PlaneGeometry(6.8, 4.2), plateMat);
    plateMesh.position.set(-0.3, 6.2, 3.96);
    grp.add(plateMesh);

    // Lower cooling vent louvers
    for (var lv = 0; lv < 4; lv++) {
      var louver = new THREE.Mesh(new THREE.BoxGeometry(5.6, 0.16, 0.12), darkHandle);
      louver.position.set(-0.3, 2.2 + lv * 0.42, 3.95);
      grp.add(louver);
    }

    // Industrial Ethernet gland on +X right side wall (connects to ISN AE port)
    var ethGland = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.42, 0.85, 16), glandMat);
    ethGland.rotation.z = Math.PI / 2;
    ethGland.position.set(5.3, 1.8, 0.8);
    grp.add(ethGland);

    return grp;
  }

  /* --------------------------------------------------------------------------
   * 2. Product 3D Entry: Unified ISN_T8 (145 x 100 mm, 4-Pair / 2-Pair PC-Switched)
   * -------------------------------------------------------------------------- */
  window.GUIDE3D_PRODUCTS.push({
    id: "isn-t8",
    name: "통합 이더넷 통신선 노이즈 측정기 (4쌍·2쌍 전환 · ISN_T8)",
    shortName: "통합 이더넷 측정기",
    status: "ready",
    sizeMm: "145 × 100 mm",
    panelNote: "판넬 2 (2층 · 12월 17일 핵심 거버 · 4쌍/2쌍 1장 통합)",
    specIds: "I1–I4, I6",
    summary:
      "1기가비트(4쌍 8선)와 100메가비트(2쌍 4선 · 크레인 대상) 이더넷을 보드 1장으로 모두 측정하는 통합 통신선 측정기입니다. 공통 노드 측 소형 2극 릴레이 4개로 PC에서 4쌍/2쌍 모드를 전환하며(무전원 기본값 = 2쌍), 고주파 릴레이 2개로 데이터선·실드 모드까지 원격 전환합니다.",
    kicadModel: {
      source: "procedural",
      glbPath: "../../../hw/isn/isn_t8/isn_t8.glb",
      note: "hw/isn/isn_t8/ KiCad 3D 내보내기 생성 시 이 경로로 교체"
    },
    defaultCamera: {
      pos: [12, 13, 17],
      target: [0, 1.1, 0]
    },
    blocks: [
      {
        id: "isn-connectors",
        name: "양단 접속 및 선택 링크 블록",
        role: "양쪽 모두 차폐 랜 포트(RJ45), 4극 나사 단자대 2개(총 8선), 2극 실드 단자를 갖추고 대칭 0 Ω 선택 링크로 사용할 단자를 고릅니다.",
        camera: { pos: [0, 10.5, 14.5], target: [0, 1.2, 3.6] }
      },
      {
        id: "isn-network",
        name: "150 Ω 저항망 + 4쌍·2쌍 전환 블록",
        role: "8선마다 402 Ω 정밀 저항 2개(총 16개)와 100 nF 커패시터 8개, 공통 노드 측 소형 2극 신호 릴레이 4개로 4쌍(1기가)과 2쌍(100메가·무전원 기본) 모두 150.5 Ω을 맞춥니다.",
        camera: { pos: [-9.0, 8.8, 6.2], target: [-4.1, 1.1, -0.8] }
      },
      {
        id: "isn-choke",
        name: "보조 장비 측 공통모드 초크 블록",
        role: "보조 장비(제어반 PC·스위치) 쪽 4쌍 각각에 2.2 mH 공통모드 초크(744272222)를 두어 외부 노이즈 유입을 막고, 비교 시험용 0 Ω 우회 자리를 함께 마련합니다.",
        camera: { pos: [9.0, 8.8, 6.2], target: [4.1, 1.2, -0.8] }
      },
      {
        id: "isn-shield-relay",
        name: "데이터선·실드 모드 전환 블록",
        role: "고주파 릴레이 2개(G6K-2F-RF)와 200 Ω 2 W 병렬 실드 결합 저항(100 Ω)으로 데이터선과 실드 모드를 전환하며, 미선택 경로는 50 Ω으로 안전 종단합니다.",
        camera: { pos: [5.5, 9.0, 7.5], target: [0, 1.2, -1.1] }
      }
    ],
    build: function (THREE, PARTS) {
      var group = new THREE.Group();
      var highlightMap = {};

      function registerPart(obj, info) {
        PARTS.tagPart(obj, info);
        highlightMap[info.id] = obj;
        group.add(obj);
        return obj;
      }

      // 1) Brushed metal reference plate (230 x 170 mm, top at y = 0)
      var plate = PARTS.createReferencePlate(230, 170);
      group.add(plate);

      // 2) Frameless unified ISN_T8 PCB (145 x 100 mm, 8 mm M3 standoffs)
      var board = PARTS.createBoard({
        wMm: 145,
        dMm: 100,
        thicknessMm: 1.6,
        maskColor: 0x145345,
        standoffHeightMm: 8,
        silkTitle: "ISN T8 4P/2P 145x100",
        silkWarn: "PoE 금지"
      });
      group.add(board);
      var topY = (board.userData && board.userData.boardTopY) || 0.96;

      // 3) Subtle block-zone overlays (4 disjoint zones, clear of corner standoffs & top silk)
      var zoneConn = PARTS.createBlockZone(128, 28.5, 0x197d71);
      zoneConn.position.set(0.0, topY + 0.012, 3.525);
      group.add(zoneConn);

      var zoneNet = PARTS.createBlockZone(50.5, 53.0, 0x2d8a7e);
      zoneNet.position.set(-4.075, topY + 0.012, -0.80);
      group.add(zoneNet);

      var zoneChoke = PARTS.createBlockZone(50.5, 53.0, 0xcf752d);
      zoneChoke.position.set(4.075, topY + 0.012, -0.80);
      group.add(zoneChoke);

      var zoneRelay = PARTS.createBlockZone(27.0, 66.0, 0x4b7485);
      zoneRelay.position.set(0.0, topY + 0.012, -1.45);
      group.add(zoneRelay);

      // ----------------------------------------------------------------------
      // BLOCK 1: isn-connectors (front +Z edge aligned + 8-wire symmetric 0R links)
      // ----------------------------------------------------------------------
      var eutRj45 = PARTS.createRJ45();
      eutRj45.position.set(-5.64, topY, 4.95);
      registerPart(eutRj45, {
        id: "eut-rj45",
        name: "시험 대상 측 차폐 랜 포트 (RJ45 · RJHSE5380)",
        role: "시험 대상 장비(크레인 센서 등)의 1기가(4쌍) 또는 100메가(2쌍) 이더넷 랜선을 직접 꽂는 비자성 차폐 커넥터입니다.",
        caution: "이더넷 전원 공급(PoE)이 켜진 장비는 절대 연결하지 마세요.",
        blockId: "isn-connectors"
      });

      var eutTb4A = PARTS.createScrewTB(4, 3.5);
      eutTb4A.position.set(-4.00, topY, 4.45);
      registerPart(eutTb4A, {
        id: "eut-tb-4p-1",
        name: "시험 대상 측 4극 나사 단자대 1 (쌍 1·2 · 3.5 mm)",
        role: "랜 플러그가 없는 케이블의 기본 2쌍(4선 · 100메가 크레인 대상 및 1기가 공용)을 나사로 고정하는 단자대입니다.",
        caution: "랜 포트와 동시에 쓰지 말고 대칭 0 Ω 선택 링크로 한쪽만 활성화하세요.",
        blockId: "isn-connectors"
      });

      var eutTb4B = PARTS.createScrewTB(4, 3.5);
      eutTb4B.position.set(-2.50, topY, 4.45);
      registerPart(eutTb4B, {
        id: "eut-tb-4p-2",
        name: "시험 대상 측 4극 나사 단자대 2 (쌍 3·4 · 3.5 mm)",
        role: "1기가비트 4쌍(총 8선) 직접 배선 시험 시 나머지 2쌍(쌍 3·4)을 연결하는 확장 4극 단자대입니다.",
        caution: "2쌍 모드(100메가)에서는 쌍 3·4가 공통 노드에서 자동 분리됩니다.",
        blockId: "isn-connectors"
      });

      var eutShieldTb = PARTS.createScrewTB(2, 5.08);
      eutShieldTb.position.set(-1.18, topY, 4.45);
      registerPart(eutShieldTb, {
        id: "eut-tb-shield",
        name: "시험 대상 측 2극 실드 단자 (1729128 · 5.08 mm)",
        role: "차폐 케이블의 금속 편조 실드선을 물리면 실드 모드에서 차폐선 노이즈를 바로 측정할 수 있습니다.",
        caution: "접지 루프가 생기지 않도록 시험 절차에 맞춰 실드 연결 길이를 짧게 유지하세요.",
        blockId: "isn-connectors"
      });

      var rfSma = PARTS.createSMA();
      rfSma.position.set(0.0, topY, 5.0);
      registerPart(rfSma, {
        id: "rf-sma-port",
        name: "50 Ω 고주파 측정 포트 (SMA · 142-0701-851)",
        role: "150 Ω 분배망 또는 실드 결합 경로에서 뽑아낸 노이즈 신호를 보호 경로와 계측기로 내보내는 출력 포트입니다.",
        caution: "처음 연결할 때는 반드시 40 dB 감쇠기(20 dB ×2)와 외장 리미터로 안전을 먼저 확인하세요.",
        blockId: "isn-connectors"
      });

      var aeShieldTb = PARTS.createScrewTB(2, 5.08);
      aeShieldTb.position.set(1.18, topY, 4.45);
      registerPart(aeShieldTb, {
        id: "ae-tb-shield",
        name: "보조 장비 측 2극 실드 단자 (1729128 · 5.08 mm)",
        role: "보조 장비(크레인 제어반 PC·스위치) 쪽 차폐 케이블의 실드선을 연결하는 5.08 mm 나사 단자입니다.",
        caution: "보조 장비 쪽 노이즈가 실드를 타고 들어오지 않는지 확인하세요.",
        blockId: "isn-connectors"
      });

      var aeTb4B = PARTS.createScrewTB(4, 3.5);
      aeTb4B.position.set(2.50, topY, 4.45);
      registerPart(aeTb4B, {
        id: "ae-tb-4p-2",
        name: "보조 장비 측 4극 나사 단자대 2 (쌍 3·4 · 3.5 mm)",
        role: "1기가비트 4쌍 직접 배선 시 보조 장비 쪽 쌍 3·4(4선)를 연결하는 단자대입니다.",
        caution: "랜 포트와 중복 연결되지 않게 대칭 0 Ω 선택 링크 실장 상태를 확인하세요.",
        blockId: "isn-connectors"
      });

      var aeTb4A = PARTS.createScrewTB(4, 3.5);
      aeTb4A.position.set(4.00, topY, 4.45);
      registerPart(aeTb4A, {
        id: "ae-tb-4p-1",
        name: "보조 장비 측 4극 나사 단자대 1 (쌍 1·2 · 3.5 mm)",
        role: "보조 장비 측 기본 2쌍(4선 · 100메가/1기가 공용)을 직접 배선할 때 사용하는 3.5 mm 단자대입니다.",
        caution: "8선 모두 랜 포트 또는 나사 단자대 한쪽에만 대칭 연결하세요.",
        blockId: "isn-connectors"
      });

      var aeRj45 = PARTS.createRJ45();
      aeRj45.position.set(5.64, topY, 4.95);
      registerPart(aeRj45, {
        id: "ae-rj45",
        name: "보조 장비 측 차폐 랜 포트 (RJ45 · RJHSE5380)",
        role: "통신 상대방인 크레인 제어반 PC나 보조 스위치의 랜선을 꽂는 4쌍·2쌍 겸용 차폐 커넥터입니다.",
        caution: "상대 장비 포트의 이더넷 전원 공급(PoE) 기능이 꺼져 있는지 먼저 확인하세요.",
        blockId: "isn-connectors"
      });

      var eutJumpers = new THREE.Group();
      for (var ej = 0; ej < 8; ej++) {
        var rEutRj = PARTS.createPassive("1206", 0x20272c);
        rEutRj.position.set(-6.28 + ej * 0.24, topY, 2.40);
        rEutRj.rotation.y = Math.PI / 2;
        eutJumpers.add(rEutRj);

        var rEutTb = PARTS.createPassive("1206", 0x7c878e);
        rEutTb.position.set(-4.08 + ej * 0.24, topY, 2.40);
        rEutTb.rotation.y = Math.PI / 2;
        eutJumpers.add(rEutTb);
      }
      registerPart(eutJumpers, {
        id: "eut-zero-links",
        name: "시험 대상 측 대칭 0 Ω 선택 링크 (1206 ×16 · 8선 선택)",
        role: "차폐 랜 포트 8선과 나사 단자대 8선 중 실제로 사용할 한쪽 커넥터만 대칭 길이를 맞춰 연결합니다.",
        caution: "양쪽 커넥터에 0 Ω 저항을 동시에 붙이면 잔여 배선(스터브)이 생겨 고속 이더넷 품질이 떨어집니다.",
        blockId: "isn-connectors"
      });

      var aeJumpers = new THREE.Group();
      for (var aj = 0; aj < 8; aj++) {
        var rAeTb = PARTS.createPassive("1206", 0x7c878e);
        rAeTb.position.set(2.40 + aj * 0.24, topY, 2.40);
        rAeTb.rotation.y = Math.PI / 2;
        aeJumpers.add(rAeTb);

        var rAeRj = PARTS.createPassive("1206", 0x20272c);
        rAeRj.position.set(4.60 + aj * 0.24, topY, 2.40);
        rAeRj.rotation.y = Math.PI / 2;
        aeJumpers.add(rAeRj);
      }
      registerPart(aeJumpers, {
        id: "ae-zero-links",
        name: "보조 장비 측 대칭 0 Ω 선택 링크 (1206 ×16 · 8선 선택)",
        role: "보조 장비 측 랜 포트 8선과 나사 단자대 8선 중 사용할 단자만 골라 4쌍 공통모드 초크 경로로 이어 줍니다.",
        caution: "차동 쌍의 대칭성이 무너지지 않도록 8선 모두 같은 방식으로 선택하세요.",
        blockId: "isn-connectors"
      });

      // ----------------------------------------------------------------------
      // BLOCK 2: isn-network (16x 402R 0.1% 1206 + 8x 100nF C0G + 4x 5V DPDT relays)
      // ----------------------------------------------------------------------
      var rowZs = [-3.10, -2.60, -1.85, -1.35, -0.60, -0.10, 0.65, 1.15];
      var resBank = new THREE.Group();
      for (var rIdx = 0; rIdx < rowZs.length; rIdx++) {
        var rz = rowZs[rIdx];
        addCopperTrace(THREE, group, -6.25, rz, -1.85, rz, topY, 0.55, 0xcfa452);

        var r1st = PARTS.createPassive("1206", 0x1b3a57);
        r1st.position.set(-5.95, topY, rz);
        resBank.add(r1st);

        var r2nd = PARTS.createPassive("1206", 0x26547c);
        r2nd.position.set(-5.20, topY, rz);
        resBank.add(r2nd);
      }
      registerPart(resBank, {
        id: "network-402r-array",
        name: "402 Ω 정밀 박막 저항 ×16 (8선 × 2개 직렬 = 804 Ω/선)",
        role: "0.1% 정밀도의 402 Ω 박막 저항(RG3216P)을 8선마다 2개 직렬로 배치합니다. 4쌍 모드는 804 Ω/선, 2쌍 모드는 쌍 1·2의 2단 저항을 우회해 402 Ω/선으로 두 모드 모두 등가 100.5 Ω을 맞춥니다.",
        caution: "고정밀 0.1% 저항이 손상되지 않도록 과전압이나 이더넷 전원 공급(PoE)을 인가하지 마세요.",
        blockId: "isn-network"
      });

      var capBank = new THREE.Group();
      for (var kIdx = 0; kIdx < rowZs.length; kIdx++) {
        var cap100n = PARTS.createPassive("1206", 0xc49a62);
        cap100n.position.set(-4.35, topY, rowZs[kIdx]);
        capBank.add(cap100n);
      }
      registerPart(capBank, {
        id: "network-100nf-caps",
        name: "100 nF C0G 결합 커패시터 ×8 (GRM31C5C2A104JA01L)",
        role: "8선 각각의 직류 성분은 막고 150 kHz 이상 공통모드 고주파 노이즈만 공통 노드 측으로 깔끔하게 넘기는 온도 안정형 커패시터입니다.",
        caution: "주파수 평탄도와 대칭성을 위해 일반 세라믹 대신 100 V C0G 정품 8개를 동일하게 유지하세요.",
        blockId: "isn-network"
      });

      var relaysP12 = new THREE.Group();
      var rlyP1 = PARTS.createRelay(9.5, 6.2, 5.0, 0x3b6e8c);
      rlyP1.position.set(-2.65, topY, -2.85);
      relaysP12.add(rlyP1);

      var rlyP2 = PARTS.createRelay(9.5, 6.2, 5.0, 0x3b6e8c);
      rlyP2.position.set(-2.65, topY, -1.60);
      relaysP12.add(rlyP2);

      registerPart(relaysP12, {
        id: "pair-mode-relays-12",
        name: "쌍 1·2 모드 전환 2극 신호 릴레이 ×2 (402 Ω 우회)",
        role: "공통 노드 측(1단 402 Ω 뒤)에 놓여, 2쌍 모드(무전원 기본값 · 100메가)에서는 2단 402 Ω을 우회하고 4쌍 모드(1기가)에서는 804 Ω 직렬 경로를 연결합니다.",
        caution: "코일 전원이 꺼져 있거나 USB 연결 전에는 자동으로 안전한 2쌍(크레인 100메가) 기본 상태로 유지됩니다.",
        blockId: "isn-network"
      });

      var relaysP34 = new THREE.Group();
      var rlyP3 = PARTS.createRelay(9.5, 6.2, 5.0, 0x3b6e8c);
      rlyP3.position.set(-2.65, topY, -0.35);
      relaysP34.add(rlyP3);

      var rlyP4 = PARTS.createRelay(9.5, 6.2, 5.0, 0x3b6e8c);
      rlyP4.position.set(-2.65, topY, 0.90);
      relaysP34.add(rlyP4);

      registerPart(relaysP34, {
        id: "pair-mode-relays-34",
        name: "쌍 3·4 모드 전환 2극 신호 릴레이 ×2 (공통 노드 분리)",
        role: "2쌍 모드(무전원 기본값)에서는 쌍 3·4를 공통 노드에서 깔끔하게 분리하고, 4쌍 모드(1기가)에서는 8선 전체를 공통 노드에 합류시킵니다.",
        caution: "4개 릴레이 코일은 CTRL_2의 RLY_3 채널 하나로 함께 구동되며, 반드시 고주파 신호를 끈 뒤 모드를 전환하세요.",
        blockId: "isn-network"
      });

      addCopperTrace(THREE, group, -1.85, -3.10, -1.85, 1.15, topY, 0.9, 0xd8b15e);
      addCopperTrace(THREE, group, -1.85, -1.45, -0.50, -1.45, topY, 0.9, 0xd8b15e);

      // ----------------------------------------------------------------------
      // BLOCK 3: isn-choke (4x Wurth 744272222 2.2 mH + 8x 0 ohm bypass pads)
      // ----------------------------------------------------------------------
      var chokeDefs = [
        { id: "ae-choke-1", z: -2.70, name: "보조 장비 측 공통모드 초크 1 (쌍 1 · 744272222)", pair: "쌍 1(100메가/1기가 공용)" },
        { id: "ae-choke-2", z: -1.45, name: "보조 장비 측 공통모드 초크 2 (쌍 2 · 744272222)", pair: "쌍 2(100메가/1기가 공용)" },
        { id: "ae-choke-3", z: -0.20, name: "보조 장비 측 공통모드 초크 3 (쌍 3 · 744272222)", pair: "쌍 3(1기가비트 확장)" },
        { id: "ae-choke-4", z: 1.05, name: "보조 장비 측 공통모드 초크 4 (쌍 4 · 744272222)", pair: "쌍 4(1기가비트 확장)" }
      ];

      for (var chIdx = 0; chIdx < chokeDefs.length; chIdx++) {
        var cd = chokeDefs[chIdx];
        var choke = PARTS.createInductorChip(10, 8.7, 5.2, 0x2c3237);
        choke.position.set(3.35, topY, cd.z);
        registerPart(choke, {
          id: cd.id,
          name: cd.name,
          role: cd.pair + "의 2.2 mH 공통모드 초크입니다. 차동 이더넷 통신 신호는 그대로 통과시키면서 보조 장비(제어반 PC·스위치)에서 흘러드는 외부 공통모드 노이즈를 차단합니다.",
          caution: "4쌍 모두 동일 부품·대칭 배선으로 유지해야 공통·차동 변환 오차가 커지지 않습니다.",
          blockId: "isn-choke"
        });
        addCopperTrace(THREE, group, 2.0, cd.z, 5.65, cd.z, topY, 0.65, 0xcfa452);
      }

      var bypassPads = new THREE.Group();
      var bypassZs = [-2.92, -2.48, -1.67, -1.23, -0.42, 0.02, 0.83, 1.27];
      for (var bIdx = 0; bIdx < bypassZs.length; bIdx++) {
        var bp = PARTS.createPassive("1206", 0x869299);
        bp.position.set(5.35, topY, bypassZs[bIdx]);
        bypassPads.add(bp);
      }
      addCopperTrace(THREE, group, 3.35, 1.05, 3.35, 2.25, topY, 0.65, 0xcfa452);
      addCopperTrace(THREE, group, 5.35, 1.05, 5.35, 2.25, topY, 0.65, 0xcfa452);

      registerPart(bypassPads, {
        id: "ae-choke-bypass",
        name: "초크 비교 시험용 0 Ω 우회 자리 (1206 ×8 · 기본 미실장)",
        role: "4쌍 공통모드 초크가 있을 때와 없을 때의 외부 노이즈 차단 효과를 직접 비교 검증할 수 있도록 마련한 우회 저항 자리입니다.",
        caution: "일반 노이즈 측정 시에는 우회 저항을 비워(미실장) 두어야 초크 4개가 정상 동작합니다.",
        blockId: "isn-choke"
      });

      // ----------------------------------------------------------------------
      // BLOCK 4: isn-shield-relay (2x G6K-2F-RF + 2x 200R 2W 2512 + 50R + 2x6 CTRL_2)
      // ----------------------------------------------------------------------
      var ctrlHeader = createPinHeader2x6(THREE);
      ctrlHeader.position.set(0.0, topY, -4.25);
      registerPart(ctrlHeader, {
        id: "ctrl2-header",
        name: "USB 제어 보드 연결 헤더 (CTRL_2 · 2×6 12핀 J_CTRL)",
        role: "뒤쪽 USB 제어 보드(CTRL_2)와 연결해 PC에서 데이터선/실드 전환(RLY_1·2)과 4쌍/2쌍 모드 전환(RLY_3)을 함께 제어하고 상태를 읽어 옵니다.",
        caution: "1번 핀 표식을 맞춰 연결하세요. 케이블이 빠지거나 무전원일 때는 안전한 2쌍 기본 상태로 유지됩니다.",
        blockId: "isn-shield-relay"
      });

      var term50 = PARTS.createPassive("1206", 0x16324a);
      term50.position.set(0.0, topY, -2.75);
      registerPart(term50, {
        id: "unused-50r-term",
        name: "미선택 경로 50 Ω 안전 종단 저항 (1206)",
        role: "현재 측정하지 않는 경로(데이터선 또는 실드)와 무전원 상태에서 내부 경로를 50 Ω으로 안정적으로 막아 두는 종단 저항입니다.",
        caution: "개방 상태로 방치하면 반사가 커지므로 50 Ω 종단 저항 납땜 상태를 확인하세요.",
        blockId: "isn-shield-relay"
      });

      var relayData = PARTS.createRelay(10.0, 6.5, 5.2, 0xf2eee3);
      relayData.position.set(0.0, topY, -1.45);
      registerPart(relayData, {
        id: "rf-relay-1",
        name: "고주파 모드 전환 릴레이 1 (G6K-2F-RF-DC5)",
        role: "4쌍/2쌍 분배망의 공통 노드를 측정 포트로 연결하거나, 실드 모드일 때 50 Ω 종단으로 넘기는 고주파 릴레이입니다.",
        caution: "반드시 고주파 신호가 꺼진 상태에서 PC 제어로 전환해 접점을 보호하세요.",
        blockId: "isn-shield-relay"
      });

      var relayShield = PARTS.createRelay(10.0, 6.5, 5.2, 0xf2eee3);
      relayShield.position.set(0.0, topY, -0.05);
      registerPart(relayShield, {
        id: "rf-relay-2",
        name: "고주파 모드 전환 릴레이 2 (G6K-2F-RF-DC5)",
        role: "실드 결합 저항(100 Ω) 경로와 데이터선 경로 중 하나를 골라 전면 50 Ω SMA 측정 포트로 내보냅니다.",
        caution: "전원이 꺼지거나 USB가 끊어지면 릴레이 코일이 꺼져 안전한 기본 상태로 복귀합니다.",
        blockId: "isn-shield-relay"
      });

      var shieldResPair = new THREE.Group();
      var r200L = PARTS.createPassive("2512", 0x23282c);
      r200L.position.set(-0.45, topY, 1.15);
      r200L.rotation.y = Math.PI / 2;
      shieldResPair.add(r200L);

      var r200R = PARTS.createPassive("2512", 0x23282c);
      r200R.position.set(0.45, topY, 1.15);
      r200R.rotation.y = Math.PI / 2;
      shieldResPair.add(r200R);

      registerPart(shieldResPair, {
        id: "shield-200r-pair",
        name: "실드 결합 200 Ω 2 W 저항 ×2 병렬 (CRM2512 · 합산 100 Ω)",
        role: "케이블 실드 단자와 측정 포트(50 Ω) 사이에 200 Ω 2 W 저항 2개를 병렬(100 Ω)로 두어 실드 모드에서도 150 Ω 조건을 맞춥니다.",
        caution: "실드에 강한 과도 전류가 실릴 수 있으므로 2 W 고전력 2512 저항 2개를 병렬 유지하세요.",
        blockId: "isn-shield-relay"
      });

      addCopperTrace(THREE, group, 0.0, -3.90, 0.0, -2.75, topY, 0.65, 0x9aa9b2);
      addCopperTrace(THREE, group, 0.0, -2.75, 0.0, 4.75, topY, 1.05, 0xd8b15e);
      addCopperTrace(THREE, group, -1.18, 4.02, -0.45, 1.48, topY, 0.80, 0xb7c2c9);
      addCopperTrace(THREE, group, 1.18, 4.02, 0.45, 1.48, topY, 0.80, 0xb7c2c9);

      return { group: group, highlightMap: highlightMap };
    }
  });

  /* --------------------------------------------------------------------------
   * 3. Usage Scene Entry: Ethernet Bench Measurement (Unified ISN_T8 · 2-Pair Crane)
   * -------------------------------------------------------------------------- */
  window.GUIDE3D_SCENES.push({
    id: "scene-isn",
    name: "이더넷 통신선 노이즈 측정 (통합 보드 · 크레인 2쌍 모드)",
    status: "ready",
    specIds: "I1–I4, I6, S1",
    summary:
      "접지 금속 기준판 위에서 시험받는 쪽(크레인 센서와 산업용 크레인 제어반 PC) 사이에 통합 이더넷 측정기(ISN_T8)를 2쌍 모드(100메가·무전원 기본값)로 끼우고, 오른쪽 측정용 고성능 데스크톱 PC 1대가 별도 USB 2가닥으로 LibreVNA와 CTRL_2를 함께 제어하는 구성입니다. 처음 연결할 때만 40 dB 감쇠기(20 dB ×2)로 안전을 확인하고, 평소 측정은 외장 리미터와 적정 경로로 진행합니다.",
    defaultCamera: {
      pos: [0, 30, 42],
      target: [0, 2.5, -0.5]
    },
    steps: [
      {
        step: 1,
        title: "시험 대상을 끈 채로 바탕 노이즈 측정",
        desc: "크레인 센서의 전원을 끈 상태에서 측정용 데스크톱 PC로 LibreVNA를 제어해 측정 경로의 바탕 노이즈를 먼저 기록합니다. 이 기준선이 있어야 통신이 켜졌을 때 올라온 노이즈만 가려낼 수 있습니다.",
        highlightIds: ["meas-pc", "cable-usb-vna", "cable-rf-1", "attenuator-1", "attenuator-2", "limiter", "cable-rf-2", "librevna"]
      },
      {
        step: 2,
        title: "이더넷 전원 차단 확인 및 첫 연결 안전 점검",
        desc: "크레인 제어반 PC(충돌방지 PC)의 이더넷 전원 공급(PoE)이 꺼져 있는지 확인한 뒤 센서 바닥 커넥터와 제어반 PC를 통합 측정기(ISN_T8)에 연결합니다. 처음 연결할 때만 40 dB 감쇠기(20 dB ×2)로 안전을 확인하고, 평소 측정은 외장 리미터와 적정 감쇠 경로로 진행합니다.",
        highlightIds: ["crane-panel-pc", "cable-ae-eth", "isn-board", "cable-eut-eth", "cable-shield", "eut-sensor", "attenuator-1", "attenuator-2", "limiter"]
      },
      {
        step: 3,
        title: "2쌍 모드 확인 및 직결 대비 통신 오류 없음 검증",
        desc: "측정용 데스크톱 PC에서 CTRL_2를 통해 통합 보드(ISN_T8)가 2쌍 모드(크레인 100메가 · 무전원 기본값)인지 확인합니다(1기가비트 장비는 PC에서 4쌍 모드로 전환). 센서를 켠 뒤 직결 대비 통신 끊김이나 오류 증가가 0인지 확인합니다.",
        highlightIds: ["meas-pc", "cable-usb-ctrl", "ctrl-board", "crane-panel-pc", "cable-ae-eth", "isn-board", "cable-eut-eth", "eut-sensor"]
      },
      {
        step: 4,
        title: "데이터선 모드 공통모드 노이즈 측정",
        desc: "측정용 데스크톱 PC에서 CTRL_2로 데이터선 모드를 선택하고, 150 Ω 조건에서 잡히는 공통모드 노이즈(계측기 전압은 실제의 약 1/3, 9.5 dB 감쇠)를 1단계 바탕 노이즈와 비교합니다. 평소 측정은 외장 리미터와 적정 경로를 유지합니다.",
        highlightIds: ["meas-pc", "cable-usb-ctrl", "cable-usb-vna", "ctrl-board", "isn-board", "cable-rf-1", "limiter", "cable-rf-2", "librevna"]
      },
      {
        step: 5,
        title: "고주파 차단 후 실드 모드로 전환해 차폐선 확인",
        desc: "반드시 고주파 신호가 꺼진 상태에서 측정용 데스크톱 PC(CTRL_2)로 실드 모드로 전환하고 현재 릴레이 상태를 다시 읽어 확인한 뒤, 100 Ω 실드 결합 경로를 통해 케이블 차폐선 노이즈를 측정합니다.",
        highlightIds: ["meas-pc", "cable-usb-ctrl", "cable-usb-vna", "ctrl-board", "cable-shield", "isn-board", "cable-rf-1", "limiter", "cable-rf-2", "librevna"]
      }
    ],
    build: function (THREE, PARTS, options) {
      var group = new THREE.Group();
      var highlightMap = {};

      function registerItem(obj, info) {
        PARTS.tagPart(obj, info);
        highlightMap[info.id] = obj;
        group.add(obj);
        return obj;
      }

      // 1) Large brushed metal reference plate (620 x 340 mm, top at y = 0)
      var refPlate = PARTS.createReferencePlate(620, 340);
      group.add(refPlate);

      // 2) Crane / EUT Side (Left): Separated Sensor Model (window.GUIDE3D_SENSOR) at (-21.5, 0, +5.5)
      var sensorMode = (options && options.sensorMode) || window.GUIDE3D_SENSOR_MODE || "detailed";
      var sensorObj = window.GUIDE3D_SENSOR
        ? (sensorMode === "generic" ? window.GUIDE3D_SENSOR.createGenericSensor(THREE, PARTS) : window.GUIDE3D_SENSOR.createDetailedSensor(THREE, PARTS))
        : PARTS.createInstrumentBox({ wMm: 120, dMm: 120, hMm: 140, bodyColor: 0x3b4d54, accentColor: 0x197d71, frontText: "시험 대상 센서" });

      var sensorPos = [-21.5, 0, 5.5];
      sensorObj.position.set(sensorPos[0], sensorPos[1], sensorPos[2]);
      registerItem(sensorObj, {
        id: "eut-sensor",
        name: "시험 대상 센서 (크레인 센서 · 바닥 커넥터 인입)",
        role: "100메가 이더넷 2쌍 통신선과 실드선이 제어부 바닥 커넥터로 연결되는 크레인 시험 대상 센서입니다.",
        caution: "1단계 바탕 노이즈 측정 시에는 반드시 전원을 꺼 두고, 3단계에서 전원을 켜 통신 오류 여부를 확인하세요."
      });

      var bcLocal = (sensorObj.userData && sensorObj.userData.bottomConnectorLocal) || [0, 0.25, 0];
      var bcWorld = [
        sensorPos[0] + (Array.isArray(bcLocal) ? bcLocal[0] : (bcLocal.x || 0)),
        sensorPos[1] + (Array.isArray(bcLocal) ? bcLocal[1] : (bcLocal.y || 0.25)),
        sensorPos[2] + (Array.isArray(bcLocal) ? bcLocal[2] : (bcLocal.z || 0))
      ];

      // 3) Crane / EUT Side (Rear-Left): Distinct Industrial Grey Steel Crane Control Panel PC at (-21.5, 0, -9.2)
      var cranePanelPc = createCraneControlPanelPC(THREE);
      cranePanelPc.position.set(-21.5, 0, -9.2);
      registerItem(cranePanelPc, {
        id: "crane-panel-pc",
        name: "크레인 제어반 PC · 충돌방지 PC (시험받는 쪽 · 산업용 스틸 제어함)",
        role: "크레인 센서와 100메가 이더넷 통신을 주고받는 시험 대상 측 산업용 제어반 PC입니다. 오른쪽 측정용 데스크톱 PC와 물리적으로 분리되어 있습니다.",
        caution: "연결 전 제어반 PC 이더넷 포트의 전원 공급(PoE)이 꺼져 있는지 반드시 확인하세요."
      });

      // 4) Measurement Side (Rear-Right): Single High-Performance Measurement Desktop PC at (+21.5, 0, -8.2)
      var measPc = createMeasurementDesktopPC(THREE);
      measPc.position.set(21.5, 0, -8.2);
      registerItem(measPc, {
        id: "meas-pc",
        name: "측정용 고성능 데스크톱 PC (타워 + 와이드 모니터)",
        role: "측정 쪽에 놓인 데스크톱 PC 1대로, 별도 USB 케이블 2가닥을 통해 LibreVNA 스펙트럼 계측과 CTRL_2 릴레이 모드 전환을 동시에 제어합니다.",
        caution: "시험받는 크레인 제어반 PC와 전원과 통신선을 섞지 말고, USB 2가닥이 정확히 각 장치에 꽂혀 있는지 확인하세요."
      });

      // 5) Center: Unified ISN_T8 board (145 x 100 mm) at (0, 0, -2.0) — operating in 2-pair crane mode
      var isnGroup = new THREE.Group();
      var isnBoard = PARTS.createBoard({
        wMm: 145,
        dMm: 100,
        thicknessMm: 1.6,
        maskColor: 0x145345,
        standoffHeightMm: 8,
        silkTitle: "ISN T8 4P/2P 145x100",
        silkWarn: "PoE 금지"
      });
      isnGroup.add(isnBoard);
      var isnTopY = (isnBoard.userData && isnBoard.userData.boardTopY) || 0.96;

      var sEutRj = PARTS.createRJ45();
      sEutRj.position.set(-5.64, isnTopY, 4.95);
      isnGroup.add(sEutRj);

      var sEutTb1 = PARTS.createScrewTB(4, 3.5);
      sEutTb1.position.set(-4.00, isnTopY, 4.45);
      isnGroup.add(sEutTb1);

      var sEutTb2 = PARTS.createScrewTB(4, 3.5);
      sEutTb2.position.set(-2.50, isnTopY, 4.45);
      isnGroup.add(sEutTb2);

      var sEutSh = PARTS.createScrewTB(2, 5.08);
      sEutSh.position.set(-1.18, isnTopY, 4.45);
      isnGroup.add(sEutSh);

      var sSma = PARTS.createSMA();
      sSma.position.set(0.0, isnTopY, 5.0);
      isnGroup.add(sSma);

      var sAeSh = PARTS.createScrewTB(2, 5.08);
      sAeSh.position.set(1.18, isnTopY, 4.45);
      isnGroup.add(sAeSh);

      var sAeTb2 = PARTS.createScrewTB(4, 3.5);
      sAeTb2.position.set(2.50, isnTopY, 4.45);
      isnGroup.add(sAeTb2);

      var sAeTb1 = PARTS.createScrewTB(4, 3.5);
      sAeTb1.position.set(4.00, isnTopY, 4.45);
      isnGroup.add(sAeTb1);

      var sAeRj = PARTS.createRJ45();
      sAeRj.position.set(5.64, isnTopY, 4.95);
      isnGroup.add(sAeRj);

      var sChkZs = [-2.70, -1.45, -0.20, 1.05];
      for (var sc = 0; sc < sChkZs.length; sc++) {
        var sChk = PARTS.createInductorChip(10, 8.7, 5.2, 0x2c3237);
        sChk.position.set(3.35, isnTopY, sChkZs[sc]);
        isnGroup.add(sChk);
      }

      var sPairZs = [-2.85, -1.60, -0.35, 0.90];
      for (var sp = 0; sp < sPairZs.length; sp++) {
        var sModeRly = PARTS.createRelay(9.5, 6.2, 5.0, 0x3b6e8c);
        sModeRly.position.set(-2.65, isnTopY, sPairZs[sp]);
        isnGroup.add(sModeRly);

        var rSample = PARTS.createPassive("1206", 0x1b3a57);
        rSample.position.set(-5.60, isnTopY, sPairZs[sp]);
        isnGroup.add(rSample);

        var cSample = PARTS.createPassive("1206", 0xc49a62);
        cSample.position.set(-4.35, isnTopY, sPairZs[sp]);
        isnGroup.add(cSample);
      }

      var sRel1 = PARTS.createRelay(10.0, 6.5, 5.2, 0xf2eee3);
      sRel1.position.set(0.0, isnTopY, -1.45);
      isnGroup.add(sRel1);

      var sRel2 = PARTS.createRelay(10.0, 6.5, 5.2, 0xf2eee3);
      sRel2.position.set(0.0, isnTopY, -0.05);
      isnGroup.add(sRel2);

      var sR200L = PARTS.createPassive("2512", 0x23282c);
      sR200L.position.set(-0.45, isnTopY, 1.15);
      sR200L.rotation.y = Math.PI / 2;
      isnGroup.add(sR200L);

      var sR200R = PARTS.createPassive("2512", 0x23282c);
      sR200R.position.set(0.45, isnTopY, 1.15);
      sR200R.rotation.y = Math.PI / 2;
      isnGroup.add(sR200R);

      var sHdr = createPinHeader2x6(THREE);
      sHdr.position.set(0.0, isnTopY, -4.25);
      isnGroup.add(sHdr);

      isnGroup.position.set(0.0, 0, -2.0);
      registerItem(isnGroup, {
        id: "isn-board",
        name: "통합 이더넷 측정기 (ISN_T8 · 145 × 100 mm · 크레인 2쌍 모드)",
        role: "4쌍(1기가)과 2쌍(100메가)을 1장으로 지원하는 통합 보드입니다. 크레인 시험에서는 무전원 기본값인 2쌍 모드로 동작하며 150 ± 20 Ω 조건으로 데이터선 또는 실드 노이즈를 추출합니다.",
        caution: "이더넷 전원 공급(PoE) 금지. 4쌍/2쌍 및 데이터선/실드 전환은 반드시 고주파 신호가 꺼진 상태에서 수행하세요."
      });

      // 6) Behind ISN: CTRL_2 USB Control Board (60 x 45 mm) at (0, 0, -10.8)
      var ctrlGroup = new THREE.Group();
      var ctrlBoard = PARTS.createBoard({
        wMm: 60,
        dMm: 45,
        thicknessMm: 1.6,
        maskColor: 0x1b4965,
        standoffHeightMm: 8,
        silkTitle: "CTRL_2 USB",
        silkWarn: ""
      });
      ctrlGroup.add(ctrlBoard);
      var ctrlTopY = (ctrlBoard.userData && ctrlBoard.userData.boardTopY) || 0.96;

      var mcu = PARTS.createIC(7, 7, 1.6, 12);
      mcu.position.set(-0.6, ctrlTopY, -0.2);
      ctrlGroup.add(mcu);

      var drv = PARTS.createIC(10, 4, 1.5, 8);
      drv.position.set(0.2, ctrlTopY, 1.15);
      ctrlGroup.add(drv);

      var usbPort = createUsbCReceptacle(THREE);
      usbPort.position.set(2.6, ctrlTopY, -0.2);
      ctrlGroup.add(usbPort);

      ctrlGroup.position.set(0.0, 0, -10.8);
      registerItem(ctrlGroup, {
        id: "ctrl-board",
        name: "USB 제어 보드 (CTRL_2 · 60 × 45 mm · 12핀 J_CTRL)",
        role: "측정용 데스크톱 PC와 USB-C로 연결되어 통합 ISN_T8의 4쌍/2쌍 모드(RLY_3)와 데이터선/실드 모드(RLY_1·2)를 함께 전환하고 상태를 읽어 줍니다.",
        caution: "USB 연결이 끊어지면 모든 릴레이 코일이 자동으로 꺼져 안전한 2쌍 기본 상태로 복귀합니다."
      });

      // 12-pin control ribbon connecting CTRL_2 front to ISN_T8 rear J_CTRL header
      var ribbon = PARTS.createCable(
        [
          [0.0, ctrlTopY + 0.35, -8.85],
          [0.0, ctrlTopY + 0.75, -7.55],
          [0.0, isnTopY + 0.45, -6.25]
        ],
        1.5,
        0x64748b
      );
      group.add(ribbon);

      // 7) Front RF Protection Chain: First-connect 20 dB x2 Attenuators -> Limiter2 -> LibreVNA
      var att1 = PARTS.createAttenuator("20 dB");
      att1.rotation.y = Math.PI / 2;
      att1.position.set(-8.6, 1.15, 9.2);
      registerItem(att1, {
        id: "attenuator-1",
        name: "외부 20 dB 감쇠기 1 (첫 연결 안전 확인용 1단)",
        role: "처음 연결할 때 예상치 못한 과도 신호가 계측기로 바로 들어가지 않도록 첫 단계에서 20 dB 낮춥니다.",
        caution: "처음 연결할 때만 40 dB(20 dB ×2)로 안전을 확인하고, 평소 측정은 외장 리미터와 적정 감쇠 경로로 진행하세요."
      });

      var att2 = PARTS.createAttenuator("20 dB");
      att2.rotation.y = Math.PI / 2;
      att2.position.set(-5.4, 1.15, 9.2);
      registerItem(att2, {
        id: "attenuator-2",
        name: "외부 20 dB 감쇠기 2 (첫 연결 안전 확인용 2단)",
        role: "1단 감쇠기와 직렬로 합산 40 dB를 확보해 최초 연결 시 LibreVNA 입력 허용 한도(−5 dBm) 안으로 안전을 확인합니다.",
        caution: "최초 안전 확인 후 과도 신호가 없음을 확인하면, 평소 측정은 외장 리미터와 적정 경로로 바꿔 감도를 확보합니다."
      });

      // Short gold barrel coupler visually joining Attenuator 1 (+X) and Attenuator 2 (-X)
      var coupler = new THREE.Mesh(
        new THREE.CylinderGeometry(0.24, 0.24, 0.46, 14),
        new THREE.MeshStandardMaterial({ color: 0xd4af37, metalness: 0.88, roughness: 0.25 })
      );
      coupler.rotation.z = Math.PI / 2;
      coupler.position.set(-7.015, 1.15, 9.2);
      group.add(coupler);

      var limGroup = new THREE.Group();
      var limBoard = PARTS.createBoard({
        wMm: 55,
        dMm: 38,
        thicknessMm: 1.6,
        maskColor: 0x7c2d12,
        standoffHeightMm: 8,
        silkTitle: "Limiter2",
        silkWarn: "증폭기 직결 금지"
      });
      limGroup.add(limBoard);
      var limTopY = (limBoard.userData && limBoard.userData.boardTopY) || 0.96;

      var limSmaIn = PARTS.createSMA();
      limSmaIn.position.set(-2.75, limTopY, 0.0);
      limSmaIn.rotation.y = -Math.PI / 2;
      limGroup.add(limSmaIn);

      var limSmaOut = PARTS.createSMA();
      limSmaOut.position.set(2.75, limTopY, 0.0);
      limSmaOut.rotation.y = Math.PI / 2;
      limGroup.add(limSmaOut);

      var gdt = new THREE.Mesh(
        new THREE.CylinderGeometry(0.32, 0.32, 0.62, 16),
        new THREE.MeshStandardMaterial({ color: 0xe6e1d3, roughness: 0.45, metalness: 0.2 })
      );
      gdt.rotation.z = Math.PI / 2;
      gdt.position.set(-1.35, limTopY + 0.32, 0.0);
      limGroup.add(gdt);

      var limR1 = PARTS.createPassive("2512", 0x20252a);
      limR1.position.set(-0.2, limTopY, -0.45);
      limGroup.add(limR1);

      var limR2 = PARTS.createPassive("2512", 0x20252a);
      limR2.position.set(-0.2, limTopY, 0.45);
      limGroup.add(limR2);

      var limDiode = PARTS.createIC(3.0, 2.5, 1.1, 3);
      limDiode.position.set(1.15, limTopY, 0.0);
      limGroup.add(limDiode);

      limGroup.position.set(1.8, 0, 9.2);
      registerItem(limGroup, {
        id: "limiter",
        name: "외장 리미터 보드 (Limiter2 · 38 × 55 mm)",
        role: "방전관과 고속 보호 다이오드, 감쇠 패드로 순간적인 고압 펄스를 잘라내어 평소 측정에서도 계측기 입력을 보호합니다.",
        caution: "보드에 '증폭기 직결 금지'가 인쇄되어 있습니다. 고출력 증폭기 출력에 바로 물리지 마세요."
      });

      // Short coax link connecting Attenuator 2 right end (-4.02) into Limiter2 left SMA (-1.97)
      var limInLink = PARTS.createCable(
        [
          [-4.02, 1.15, 9.2],
          [-3.00, 1.15, 9.2],
          [-1.97, 1.02, 9.2]
        ],
        1.8,
        0x1d2226
      );
      group.add(limInLink);

      var vnaBox = PARTS.createInstrumentBox({
        wMm: 120,
        dMm: 78,
        hMm: 34,
        bodyColor: 0x172e33,
        accentColor: 0x197d71,
        frontText: "LibreVNA (스펙트럼 입력)"
      });
      var vnaSma = PARTS.createSMA();
      vnaSma.position.set(-6.0, 1.4, 0.0);
      vnaSma.rotation.y = -Math.PI / 2;
      vnaBox.add(vnaSma);

      // Rear USB-C receptacle on LibreVNA (-Z wall, facing Measurement Desktop PC)
      var vnaUsb = createUsbCReceptacle(THREE);
      vnaUsb.rotation.y = Math.PI / 2;
      vnaUsb.position.set(0.0, 1.2, -3.95);
      vnaBox.add(vnaUsb);

      vnaBox.position.set(18.2, 0, 9.2);
      registerItem(vnaBox, {
        id: "librevna",
        name: "스펙트럼 분석기 (LibreVNA · 스펙트럼 모드)",
        role: "통합 ISN_T8 측정 포트에서 나온 노이즈 신호를 주파수별 스펙트럼으로 읽어 측정용 데스크톱 PC로 전송합니다.",
        caution: "스펙트럼 분석 입력 권장 한도는 −5 dBm(절대 최대 +10 dBm)입니다. 첫 연결은 40 dB 감쇠기로 안전 확인 후 평소 측정을 진행하세요."
      });

      // ----------------------------------------------------------------------
      // 8) Bench Cables (clean smooth 3D arches, bottom sensor entry, 2 separate USB cables)
      // ----------------------------------------------------------------------
      // EUT blue Ethernet cable: ISN left-front RJ45 -> Crane sensor bottom connector
      var cableEutEth = PARTS.createCable(
        [
          [-5.64, 1.55, 2.95],
          [-7.8, 1.45, 4.4],
          [-12.5, 0.65, 5.2],
          [bcWorld[0] + 2.6, 0.30, bcWorld[2] + 0.15],
          [bcWorld[0] + 0.16, Math.max(0.18, bcWorld[1] - 0.08), bcWorld[2]],
          [bcWorld[0] + 0.08, bcWorld[1], bcWorld[2]]
        ],
        2.5,
        0x2563eb
      );
      registerItem(cableEutEth, {
        id: "cable-eut-eth",
        name: "시험 대상 측 이더넷 랜선 (파란색 · 센서 바닥 인입)",
        role: "통합 ISN_T8 왼쪽 시험 대상 포트에서 크레인 센서 제어부 바닥 커넥터로 직접 이어지는 100메가 이더넷 통신선입니다.",
        caution: "직결했을 때와 비교해 100메가 통신 속도 유지와 오류 수 차이가 0인지 3단계에서 확인하세요."
      });

      // Shield lead (grey braided wire): ISN left shield TB -> Crane sensor bottom connector
      var cableShield = PARTS.createCable(
        [
          [-1.18, 1.35, 2.65],
          [-3.6, 1.05, 5.2],
          [-10.8, 0.55, 6.3],
          [bcWorld[0] + 2.4, 0.28, bcWorld[2] + 1.0],
          [bcWorld[0] - 0.08, Math.max(0.18, bcWorld[1] - 0.08), bcWorld[2] + 0.18],
          [bcWorld[0] - 0.10, bcWorld[1], bcWorld[2] + 0.12]
        ],
        1.6,
        0x94a3b8
      );
      registerItem(cableShield, {
        id: "cable-shield",
        name: "케이블 실드 연결선 (회색 · 센서 바닥 인입)",
        role: "차폐 케이블의 금속 실드를 센서 바닥 커넥터에서 ISN 실드 단자로 연결해 5단계 실드 모드에서 차폐선 노이즈를 측정합니다.",
        caution: "실드가 없는 비차폐 케이블을 시험할 때는 생략하며, 연결 시 선을 불필요하게 길게 감아 두지 마세요."
      });

      // AE blue Ethernet cable: ISN right-front RJ45 -> loops cleanly behind CTRL_2 -> Crane Control Panel PC (+X gland)
      var cableAeEth = PARTS.createCable(
        [
          [5.64, 1.55, 2.95],
          [9.4, 1.35, 2.6],
          [9.8, 0.55, -6.5],
          [8.0, 0.50, -14.2],
          [0.0, 0.50, -14.6],
          [-9.5, 0.65, -13.2],
          [-14.2, 1.45, -9.2],
          [-16.2, 1.80, -8.4]
        ],
        2.5,
        0x2563eb
      );
      registerItem(cableAeEth, {
        id: "cable-ae-eth",
        name: "제어반 측 이더넷 랜선 (파란색 · ISN ↔ 크레인 제어반 PC)",
        role: "통합 ISN_T8의 오른쪽 보조 장비 포트와 시험받는 쪽 크레인 제어반 PC(충돌방지 PC)를 연결해 100메가 통신 링크를 이어 줍니다.",
        caution: "연결 전 제어반 PC 포트의 이더넷 전원 공급(PoE)이 꺼져 있는지 확인하세요."
      });

      // USB Cable #1: Measurement Desktop PC <-> CTRL_2 (passes cleanly above AE cable at x=9.8)
      var cableUsbCtrl = PARTS.createCable(
        [
          [3.0, 1.15, -11.0],
          [6.8, 1.55, -10.8],
          [11.2, 1.75, -10.6],
          [15.4, 1.50, -10.4]
        ],
        1.9,
        0x22262b
      );
      registerItem(cableUsbCtrl, {
        id: "cable-usb-ctrl",
        name: "제어용 USB-C 케이블 (측정용 데스크톱 PC ↔ CTRL_2)",
        role: "측정용 고성능 데스크톱 PC에서 CTRL_2 보드로 전원을 공급하고 4쌍/2쌍 모드와 데이터선/실드 모드를 원격 전환합니다.",
        caution: "윈도우·리눅스에서 드라이버 없이 바로 인식됩니다. 측정 중 케이블이 빠지지 않게 정리하세요."
      });

      // USB Cable #2: Measurement Desktop PC <-> LibreVNA
      var cableUsbVna = PARTS.createCable(
        [
          [17.8, 1.40, -4.5],
          [18.6, 1.25, -0.5],
          [18.6, 1.25, 2.8],
          [18.2, 1.35, 5.25]
        ],
        1.9,
        0x197d71
      );
      registerItem(cableUsbVna, {
        id: "cable-usb-vna",
        name: "계측용 USB 케이블 (측정용 데스크톱 PC ↔ LibreVNA)",
        role: "측정용 고성능 데스크톱 PC가 LibreVNA 스펙트럼 분석기를 직접 제어하고 바탕·데이터선·실드 노이즈 데이터를 수집하는 전용 USB 케이블입니다.",
        caution: "CTRL_2 제어용 USB 케이블과 별도 포트로 연결해 통신 간섭을 줄이세요."
      });

      // RF Coax Cable #1 (ISN center front SMA -> Attenuator #1 left input)
      var cableRf1 = PARTS.createCable(
        [
          [0.0, 1.02, 3.98],
          [-0.6, 1.2, 5.8],
          [-5.4, 1.2, 6.9],
          [-11.4, 1.15, 7.6],
          [-10.0, 1.15, 9.2]
        ],
        2.1,
        0x181c20
      );
      registerItem(cableRf1, {
        id: "cable-rf-1",
        name: "측정 포트 동축 케이블 1 (ISN → 보호 경로 입력)",
        role: "통합 ISN_T8 전면 50 Ω SMA 포트에서 뽑아낸 노이즈 신호를 첫 연결 안전 점검용 감쇠기·리미터 경로로 전달하는 50 Ω 동축선입니다.",
        caution: "SMA 커넥터를 손으로 끝까지 균일하게 조여 접촉 불량이나 외부 노이즈 유입을 막으세요."
      });

      // RF Coax Cable #2 (Limiter2 right SMA -> LibreVNA left SMA)
      var cableRf2 = PARTS.createCable(
        [
          [5.52, 1.02, 9.2],
          [7.4, 1.28, 9.2],
          [9.4, 1.40, 9.2],
          [11.2, 1.42, 9.2]
        ],
        2.1,
        0x181c20
      );
      registerItem(cableRf2, {
        id: "cable-rf-2",
        name: "계측기 입력 동축 케이블 2 (리미터 → LibreVNA)",
        role: "보호 경로를 거친 고주파 신호를 LibreVNA 분석기 스펙트럼 입력 단자로 연결합니다.",
        caution: "1단계 바탕 노이즈 측정과 4·5단계 본 측정에서 같은 감쇠 조건과 케이블 경로를 기록·유지해야 정확히 비교됩니다."
      });

      return { group: group, highlightMap: highlightMap };
    }
  });
})();
