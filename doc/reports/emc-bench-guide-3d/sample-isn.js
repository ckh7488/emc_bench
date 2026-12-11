/* ============================================================================
 * sample-isn.js — 이더넷 통신선 노이즈 측정기 (2쌍 · ISN T4)
 *   1) 기능 블록별 회로 개념도 SVG (window.GUIDE3D_SCHEMATICS)
 *   2) ISN T4 제품 3D 모델 (window.GUIDE3D_PRODUCTS)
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
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 210" width="100%" height="auto" role="img" aria-label="양단 접속 및 선택 링크 블록 회로 개념도">',
    '  <rect x="0" y="0" width="440" height="210" rx="8" fill="#ffffff" stroke="#d9e1e4" stroke-width="1.2"/>',
    '  <text x="14" y="20" font-size="11.5" font-weight="700" fill="#172e33" font-family="system-ui, -apple-system, sans-serif">양단 접속 단자 및 대칭 0 Ω 선택 링크</text>',
    '  <text x="426" y="20" text-anchor="end" font-size="9.5" fill="#5f737b" font-family="system-ui, -apple-system, sans-serif">랜선 · 직접 배선 · 실드 겸용</text>',

    '  <!-- Left EUT bay -->',
    '  <rect x="14" y="30" width="128" height="138" rx="6" fill="#eaf4f1" stroke="#197d71" stroke-width="1.4"/>',
    '  <text x="78" y="46" text-anchor="middle" font-size="10.5" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">시험 대상 측 (왼쪽)</text>',
    '  <rect x="22" y="54" width="112" height="30" rx="4" fill="#ffffff" stroke="#197d71" stroke-width="1"/>',
    '  <text x="78" y="67" text-anchor="middle" font-size="9.5" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">차폐 랜 포트 (RJ45)</text>',
    '  <text x="78" y="79" text-anchor="middle" font-size="8.5" fill="#5f737b" font-family="system-ui, sans-serif">100메가 이더넷 2쌍</text>',
    '  <rect x="22" y="90" width="112" height="30" rx="4" fill="#ffffff" stroke="#197d71" stroke-width="1"/>',
    '  <text x="78" y="103" text-anchor="middle" font-size="9.5" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">4극 나사 단자대</text>',
    '  <text x="78" y="115" text-anchor="middle" font-size="8.5" fill="#5f737b" font-family="system-ui, sans-serif">직접 배선 (3.5 mm)</text>',
    '  <rect x="22" y="126" width="112" height="34" rx="4" fill="#ffffff" stroke="#5f737b" stroke-width="1"/>',
    '  <text x="78" y="140" text-anchor="middle" font-size="9.5" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">2극 실드 단자</text>',
    '  <text x="78" y="152" text-anchor="middle" font-size="8.5" fill="#5f737b" font-family="system-ui, sans-serif">케이블 차폐선 (5.08 mm)</text>',

    '  <!-- Center selector links & signal path -->',
    '  <line x1="134" y1="69" x2="162" y2="69" stroke="#172e33" stroke-width="1.6"/>',
    '  <line x1="134" y1="105" x2="162" y2="105" stroke="#5f737b" stroke-width="1.4" stroke-dasharray="3 2"/>',
    '  <rect x="162" y="56" width="46" height="60" rx="4" fill="#fdf4ec" stroke="#cf752d" stroke-width="1.2" stroke-dasharray="4 2"/>',
    '  <text x="185" y="72" text-anchor="middle" font-size="8.8" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">대칭 0 Ω</text>',
    '  <text x="185" y="84" text-anchor="middle" font-size="8.2" fill="#172e33" font-family="system-ui, sans-serif">선택 저항</text>',
    '  <text x="185" y="96" text-anchor="middle" font-size="7.8" fill="#5f737b" font-family="system-ui, sans-serif">한쪽만</text>',
    '  <text x="185" y="107" text-anchor="middle" font-size="7.8" fill="#5f737b" font-family="system-ui, sans-serif">연결</text>',

    '  <line x1="208" y1="86" x2="232" y2="86" stroke="#197d71" stroke-width="2"/>',
    '  <rect x="232" y="56" width="46" height="60" rx="4" fill="#fdf4ec" stroke="#cf752d" stroke-width="1.2" stroke-dasharray="4 2"/>',
    '  <text x="255" y="72" text-anchor="middle" font-size="8.8" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">대칭 0 Ω</text>',
    '  <text x="255" y="84" text-anchor="middle" font-size="8.2" fill="#172e33" font-family="system-ui, sans-serif">선택 저항</text>',
    '  <text x="255" y="96" text-anchor="middle" font-size="7.8" fill="#5f737b" font-family="system-ui, sans-serif">한쪽만</text>',
    '  <text x="255" y="107" text-anchor="middle" font-size="7.8" fill="#5f737b" font-family="system-ui, sans-serif">연결</text>',
    '  <line x1="278" y1="69" x2="306" y2="69" stroke="#172e33" stroke-width="1.6"/>',
    '  <line x1="278" y1="105" x2="306" y2="105" stroke="#5f737b" stroke-width="1.4" stroke-dasharray="3 2"/>',

    '  <!-- Center branch down to measurement network & shield path -->',
    '  <line x1="220" y1="86" x2="220" y2="128" stroke="#197d71" stroke-width="1.6"/>',
    '  <polygon points="216,125 224,125 220,132" fill="#197d71"/>',
    '  <rect x="160" y="132" width="120" height="28" rx="4" fill="#172e33"/>',
    '  <text x="220" y="144" text-anchor="middle" font-size="8.8" font-weight="700" fill="#ffffff" font-family="system-ui, sans-serif">150 Ω 분배망 · 초크</text>',
    '  <text x="220" y="155" text-anchor="middle" font-size="7.8" fill="#eaf4f1" font-family="system-ui, sans-serif">4선 공통모드 신호 분기</text>',

    '  <!-- Shield bridge -->',
    '  <line x1="134" y1="143" x2="160" y2="143" stroke="#5f737b" stroke-width="1.2" stroke-dasharray="2 2"/>',
    '  <line x1="280" y1="143" x2="306" y2="143" stroke="#5f737b" stroke-width="1.2" stroke-dasharray="2 2"/>',

    '  <!-- Right AE bay -->',
    '  <rect x="298" y="30" width="128" height="138" rx="6" fill="#eaf4f1" stroke="#197d71" stroke-width="1.4"/>',
    '  <text x="362" y="46" text-anchor="middle" font-size="10.5" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">보조 장비 측 (오른쪽)</text>',
    '  <rect x="306" y="54" width="112" height="30" rx="4" fill="#ffffff" stroke="#197d71" stroke-width="1"/>',
    '  <text x="362" y="67" text-anchor="middle" font-size="9.5" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">차폐 랜 포트 (RJ45)</text>',
    '  <text x="362" y="79" text-anchor="middle" font-size="8.5" fill="#5f737b" font-family="system-ui, sans-serif">스위치 · PC 연결</text>',
    '  <rect x="306" y="90" width="112" height="30" rx="4" fill="#ffffff" stroke="#197d71" stroke-width="1"/>',
    '  <text x="362" y="103" text-anchor="middle" font-size="9.5" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">4극 나사 단자대</text>',
    '  <text x="362" y="115" text-anchor="middle" font-size="8.5" fill="#5f737b" font-family="system-ui, sans-serif">직접 배선 (3.5 mm)</text>',
    '  <rect x="306" y="126" width="112" height="34" rx="4" fill="#ffffff" stroke="#5f737b" stroke-width="1"/>',
    '  <text x="362" y="140" text-anchor="middle" font-size="9.5" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">2극 실드 단자</text>',
    '  <text x="362" y="152" text-anchor="middle" font-size="8.5" fill="#5f737b" font-family="system-ui, sans-serif">보조 장비 차폐선</text>',

    '  <!-- Bottom warning -->',
    '  <rect x="14" y="176" width="412" height="24" rx="4" fill="#fdf4ec" stroke="#cf752d" stroke-width="1.3"/>',
    '  <text x="220" y="192" text-anchor="middle" font-size="10" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">주의: 이더넷 전원 공급(PoE) 금지 — 데이터 신호만 연결하세요</text>',
    '</svg>'
  ].join("\n");

  window.GUIDE3D_SCHEMATICS["isn-network"] = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 210" width="100%" height="auto" role="img" aria-label="150옴 공통모드 임피던스 분배망 회로 개념도">',
    '  <rect x="0" y="0" width="440" height="210" rx="8" fill="#ffffff" stroke="#d9e1e4" stroke-width="1.2"/>',
    '  <text x="14" y="20" font-size="11.5" font-weight="700" fill="#172e33" font-family="system-ui, -apple-system, sans-serif">150 Ω 공통모드 임피던스 · 전압 분배망</text>',
    '  <text x="426" y="20" text-anchor="end" font-size="9.5" fill="#5f737b" font-family="system-ui, sans-serif">4선 대칭 정밀 저항 + 결합 커패시터</text>',

    '  <!-- 4 data lines -->',
    '  <text x="16" y="45" font-size="9" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">송신 (+)</text>',
    '  <text x="16" y="71" font-size="9" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">송신 (−)</text>',
    '  <text x="16" y="97" font-size="9" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">수신 (+)</text>',
    '  <text x="16" y="123" font-size="9" font-weight="600" fill="#172e33" font-family="system-ui, sans-serif">수신 (−)</text>',

    '  <!-- Row 1..4 resistors (402 ohm) + capacitors (100 nF) -->',
    '  <g stroke="#172e33" stroke-width="1.5" fill="none">',
    '    <line x1="60" y1="42" x2="86" y2="42"/><rect x="86" y="34" width="60" height="16" rx="2" fill="#eaf4f1" stroke="#197d71"/>',
    '    <line x1="146" y1="42" x2="178" y2="42"/><line x1="178" y1="34" x2="178" y2="50" stroke="#cf752d" stroke-width="2"/><line x1="185" y1="34" x2="185" y2="50" stroke="#cf752d" stroke-width="2"/>',
    '    <line x1="185" y1="42" x2="236" y2="42"/>',

    '    <line x1="60" y1="68" x2="86" y2="68"/><rect x="86" y="60" width="60" height="16" rx="2" fill="#eaf4f1" stroke="#197d71"/>',
    '    <line x1="146" y1="68" x2="178" y2="68"/><line x1="178" y1="60" x2="178" y2="76" stroke="#cf752d" stroke-width="2"/><line x1="185" y1="60" x2="185" y2="76" stroke="#cf752d" stroke-width="2"/>',
    '    <line x1="185" y1="68" x2="236" y2="68"/>',

    '    <line x1="60" y1="94" x2="86" y2="94"/><rect x="86" y="86" width="60" height="16" rx="2" fill="#eaf4f1" stroke="#197d71"/>',
    '    <line x1="146" y1="94" x2="178" y2="94"/><line x1="178" y1="86" x2="178" y2="102" stroke="#cf752d" stroke-width="2"/><line x1="185" y1="86" x2="185" y2="102" stroke="#cf752d" stroke-width="2"/>',
    '    <line x1="185" y1="94" x2="236" y2="94"/>',

    '    <line x1="60" y1="120" x2="86" y2="120"/><rect x="86" y="112" width="60" height="16" rx="2" fill="#eaf4f1" stroke="#197d71"/>',
    '    <line x1="146" y1="120" x2="178" y2="120"/><line x1="178" y1="112" x2="178" y2="128" stroke="#cf752d" stroke-width="2"/><line x1="185" y1="112" x2="185" y2="128" stroke="#cf752d" stroke-width="2"/>',
    '    <line x1="185" y1="120" x2="236" y2="120"/>',
    '  </g>',

    '  <text x="116" y="45" text-anchor="middle" font-size="8.5" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">402 Ω (0.1%)</text>',
    '  <text x="116" y="71" text-anchor="middle" font-size="8.5" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">402 Ω (0.1%)</text>',
    '  <text x="116" y="97" text-anchor="middle" font-size="8.5" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">402 Ω (0.1%)</text>',
    '  <text x="116" y="123" text-anchor="middle" font-size="8.5" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">402 Ω (0.1%)</text>',

    '  <text x="182" y="142" text-anchor="middle" font-size="8.5" font-weight="600" fill="#cf752d" font-family="system-ui, sans-serif">100 nF 결합 커패시터 ×4</text>',

    '  <!-- Common summing node -->',
    '  <line x1="236" y1="42" x2="236" y2="120" stroke="#197d71" stroke-width="2.4"/>',
    '  <circle cx="236" cy="81" r="4" fill="#197d71"/>',
    '  <line x1="236" y1="81" x2="288" y2="81" stroke="#197d71" stroke-width="2.2"/>',
    '  <polygon points="284,77 284,85 292,81" fill="#197d71"/>',
    '  <text x="262" y="73" text-anchor="middle" font-size="8.5" font-weight="700" fill="#197d71" font-family="system-ui, sans-serif">공통 노드</text>',
    '  <text x="262" y="95" text-anchor="middle" font-size="8" fill="#5f737b" font-family="system-ui, sans-serif">등가 100.5 Ω</text>',

    '  <!-- Receiver port box -->',
    '  <rect x="294" y="48" width="132" height="66" rx="6" fill="#172e33"/>',
    '  <text x="360" y="68" text-anchor="middle" font-size="10" font-weight="700" fill="#ffffff" font-family="system-ui, sans-serif">고주파 측정 포트</text>',
    '  <text x="360" y="84" text-anchor="middle" font-size="9.5" font-weight="700" fill="#eaf4f1" font-family="system-ui, sans-serif">계측기 입력 50 Ω</text>',
    '  <text x="360" y="100" text-anchor="middle" font-size="8.3" fill="#cf752d" font-family="system-ui, sans-serif">전압 분배 ≈ 1/3 (9.5 dB)</text>',

    '  <!-- Bottom summary formula box -->',
    '  <rect x="14" y="152" width="412" height="48" rx="6" fill="#eaf4f1" stroke="#197d71" stroke-width="1.2"/>',
    '  <text x="220" y="171" text-anchor="middle" font-size="10" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">공통모드 임피던스 = (402 Ω ÷ 4) + 50 Ω = 150.5 Ω  (규격 150 ± 20 Ω)</text>',
    '  <text x="220" y="189" text-anchor="middle" font-size="9.3" fill="#5f737b" font-family="system-ui, sans-serif">계측기에 잡히는 전압은 실제 공통모드 노이즈의 약 1/3 — 비교·복원 기준 일정</text>',
    '</svg>'
  ].join("\n");

  window.GUIDE3D_SCHEMATICS["isn-choke"] = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 210" width="100%" height="auto" role="img" aria-label="보조 장비 측 공통모드 초크 블록 회로 개념도">',
    '  <rect x="0" y="0" width="440" height="210" rx="8" fill="#ffffff" stroke="#d9e1e4" stroke-width="1.2"/>',
    '  <text x="14" y="20" font-size="11.5" font-weight="700" fill="#172e33" font-family="system-ui, -apple-system, sans-serif">보조 장비 측 공통모드 초크 (외부 노이즈 차단)</text>',
    '  <text x="426" y="20" text-anchor="end" font-size="9.5" fill="#5f737b" font-family="system-ui, sans-serif">2.2 mH 초크 ×2 + 0 Ω 우회 자리</text>',

    '  <!-- Left side label -->',
    '  <rect x="14" y="42" width="88" height="100" rx="5" fill="#eaf4f1" stroke="#197d71" stroke-width="1.2"/>',
    '  <text x="58" y="84" text-anchor="middle" font-size="10" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">시험 대상 ·</text>',
    '  <text x="58" y="99" text-anchor="middle" font-size="10" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">150 Ω 분배망</text>',
    '  <text x="58" y="116" text-anchor="middle" font-size="8.3" fill="#5f737b" font-family="system-ui, sans-serif">측정 영역</text>',

    '  <!-- Right side label -->',
    '  <rect x="338" y="42" width="88" height="100" rx="5" fill="#f4f6f7" stroke="#5f737b" stroke-width="1.2"/>',
    '  <text x="382" y="84" text-anchor="middle" font-size="10" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">보조 장비 측</text>',
    '  <text x="382" y="99" text-anchor="middle" font-size="9.5" fill="#172e33" font-family="system-ui, sans-serif">(스위치 · PC)</text>',
    '  <text x="382" y="116" text-anchor="middle" font-size="8.3" fill="#cf752d" font-family="system-ui, sans-serif">외부 노이즈 차단</text>',

    '  <!-- Choke 1 (Pair 1) -->',
    '  <rect x="128" y="38" width="184" height="48" rx="5" fill="#eaf4f1" stroke="#197d71" stroke-width="1.4"/>',
    '  <line x1="102" y1="52" x2="154" y2="52" stroke="#172e33" stroke-width="1.6"/>',
    '  <line x1="102" y1="74" x2="154" y2="74" stroke="#172e33" stroke-width="1.6"/>',
    '  <path d="M154,52 q7,-10 14,0 q7,-10 14,0 q7,-10 14,0 q7,-10 14,0" fill="none" stroke="#197d71" stroke-width="1.8"/>',
    '  <line x1="156" y1="61" x2="208" y2="61" stroke="#5f737b" stroke-width="1.2"/>',
    '  <line x1="156" y1="65" x2="208" y2="65" stroke="#5f737b" stroke-width="1.2"/>',
    '  <path d="M154,74 q7,10 14,0 q7,10 14,0 q7,10 14,0 q7,10 14,0" fill="none" stroke="#197d71" stroke-width="1.8"/>',
    '  <line x1="210" y1="52" x2="338" y2="52" stroke="#172e33" stroke-width="1.6"/>',
    '  <line x1="210" y1="74" x2="338" y2="74" stroke="#172e33" stroke-width="1.6"/>',
    '  <text x="262" y="59" text-anchor="middle" font-size="8.8" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">쌍 1 (송신)</text>',
    '  <text x="262" y="71" text-anchor="middle" font-size="8.2" fill="#197d71" font-family="system-ui, sans-serif">2.2 mH 초크</text>',

    '  <!-- Choke 2 (Pair 2) -->',
    '  <rect x="128" y="96" width="184" height="48" rx="5" fill="#eaf4f1" stroke="#197d71" stroke-width="1.4"/>',
    '  <line x1="102" y1="110" x2="154" y2="110" stroke="#172e33" stroke-width="1.6"/>',
    '  <line x1="102" y1="132" x2="154" y2="132" stroke="#172e33" stroke-width="1.6"/>',
    '  <path d="M154,110 q7,-10 14,0 q7,-10 14,0 q7,-10 14,0 q7,-10 14,0" fill="none" stroke="#197d71" stroke-width="1.8"/>',
    '  <line x1="156" y1="119" x2="208" y2="119" stroke="#5f737b" stroke-width="1.2"/>',
    '  <line x1="156" y1="123" x2="208" y2="123" stroke="#5f737b" stroke-width="1.2"/>',
    '  <path d="M154,132 q7,10 14,0 q7,10 14,0 q7,10 14,0 q7,10 14,0" fill="none" stroke="#197d71" stroke-width="1.8"/>',
    '  <line x1="210" y1="110" x2="338" y2="110" stroke="#172e33" stroke-width="1.6"/>',
    '  <line x1="210" y1="132" x2="338" y2="132" stroke="#172e33" stroke-width="1.6"/>',
    '  <text x="262" y="117" text-anchor="middle" font-size="8.8" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">쌍 2 (수신)</text>',
    '  <text x="262" y="129" text-anchor="middle" font-size="8.2" fill="#197d71" font-family="system-ui, sans-serif">2.2 mH 초크</text>',

    '  <!-- Bypass dashed option + effect legend -->',
    '  <rect x="14" y="154" width="212" height="44" rx="5" fill="#fdf4ec" stroke="#cf752d" stroke-width="1.2" stroke-dasharray="4 2"/>',
    '  <text x="120" y="172" text-anchor="middle" font-size="9.3" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">비교 시험용 0 Ω 우회 자리</text>',
    '  <text x="120" y="188" text-anchor="middle" font-size="8.3" fill="#5f737b" font-family="system-ui, sans-serif">평소 미실장 · 초크 유무 비교 시 장착</text>',

    '  <rect x="234" y="154" width="192" height="44" rx="5" fill="#172e33"/>',
    '  <text x="330" y="172" text-anchor="middle" font-size="9" font-weight="700" fill="#eaf4f1" font-family="system-ui, sans-serif">통신 신호(차동): 그대로 통과 ✓</text>',
    '  <text x="330" y="188" text-anchor="middle" font-size="9" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">외부 노이즈(공통): 높게 차단 ✕</text>',
    '</svg>'
  ].join("\n");

  window.GUIDE3D_SCHEMATICS["isn-shield-relay"] = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 210" width="100%" height="auto" role="img" aria-label="데이터선 및 실드 모드 전환 블록 회로 개념도">',
    '  <rect x="0" y="0" width="440" height="210" rx="8" fill="#ffffff" stroke="#d9e1e4" stroke-width="1.2"/>',
    '  <text x="14" y="20" font-size="11.5" font-weight="700" fill="#172e33" font-family="system-ui, -apple-system, sans-serif">데이터선 · 실드 모드 전환 (고주파 릴레이 ×2)</text>',
    '  <text x="426" y="20" text-anchor="end" font-size="9.5" fill="#5f737b" font-family="system-ui, sans-serif">PC 원격 전환 · 미선택 경로 50 Ω 종단</text>',

    '  <!-- Input 1: Data line common node -->',
    '  <rect x="14" y="36" width="134" height="36" rx="5" fill="#eaf4f1" stroke="#197d71" stroke-width="1.3"/>',
    '  <text x="81" y="52" text-anchor="middle" font-size="9.5" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">데이터선 공통 노드</text>',
    '  <text x="81" y="65" text-anchor="middle" font-size="8.3" fill="#197d71" font-family="system-ui, sans-serif">4선 분배망 (100.5 Ω)</text>',
    '  <line x1="148" y1="54" x2="188" y2="54" stroke="#197d71" stroke-width="2"/>',

    '  <!-- Input 2: Shield terminal + 200 ohm x2 parallel -->',
    '  <rect x="14" y="92" width="76" height="48" rx="5" fill="#f4f6f7" stroke="#5f737b" stroke-width="1.2"/>',
    '  <text x="52" y="113" text-anchor="middle" font-size="9.3" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">케이블</text>',
    '  <text x="52" y="126" text-anchor="middle" font-size="9.3" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">실드 단자</text>',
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
    '  <text x="137" y="151" text-anchor="middle" font-size="8.2" font-weight="600" fill="#cf752d" font-family="system-ui, sans-serif">병렬 결합 = 100 Ω</text>',

    '  <!-- Relay switch block -->',
    '  <rect x="188" y="36" width="114" height="106" rx="6" fill="#ffffff" stroke="#172e33" stroke-width="1.6"/>',
    '  <text x="245" y="52" text-anchor="middle" font-size="9.5" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">고주파 릴레이 ×2</text>',
    '  <text x="245" y="64" text-anchor="middle" font-size="8" fill="#5f737b" font-family="system-ui, sans-serif">(G6K-2F-RF)</text>',
    '  <!-- Switch contacts -->',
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
    '  <text x="220" y="178" text-anchor="middle" font-size="9.5" font-weight="700" fill="#172e33" font-family="system-ui, sans-serif">PC USB 제어 보드(CTRL_2)로 모드 전환 및 현재 상태 읽기</text>',
    '  <text x="220" y="193" text-anchor="middle" font-size="9" font-weight="700" fill="#cf752d" font-family="system-ui, sans-serif">주의: 반드시 고주파 신호가 꺼진 상태에서만 모드를 전환하세요</text>',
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

  function createPinHeader2x5(THREE) {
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
    var housing = new THREE.Mesh(new THREE.BoxGeometry(1.48, 0.58, 0.64), bodyMat);
    housing.position.y = 0.29;
    grp.add(housing);

    var slot = new THREE.Mesh(
      new THREE.BoxGeometry(1.30, 0.34, 0.46),
      new THREE.MeshStandardMaterial({ color: 0x101315, roughness: 0.8 })
    );
    slot.position.y = 0.44;
    grp.add(slot);

    var pinGeom = new THREE.BoxGeometry(0.064, 0.52, 0.064);
    for (var col = 0; col < 5; col++) {
      for (var row = 0; row < 2; row++) {
        var pin = new THREE.Mesh(pinGeom, pinMat);
        pin.position.set(-0.508 + col * 0.254, 0.36, -0.127 + row * 0.254);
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

  /* --------------------------------------------------------------------------
   * 2. Product 3D Entry: ISN T4 (145 x 100 mm, 2-pair 100BASE-TX)
   * -------------------------------------------------------------------------- */
  window.GUIDE3D_PRODUCTS.push({
    id: "isn-t4",
    name: "이더넷 통신선 노이즈 측정기 (2쌍 · ISN T4)",
    shortName: "이더넷 측정기 (T4)",
    status: "ready",
    sizeMm: "145 × 100 mm",
    panelNote: "판넬 2 (2층 2 oz · 12월 17일 핵심 거버)",
    specIds: "I1–I4, I6",
    summary:
      "100메가 이더넷 통신(2쌍 4선)을 끊지 않고 살린 채, 케이블에 실린 공통모드 노이즈를 국제 표준과 같은 150 Ω 조건으로 뽑아 측정하는 보드입니다. 랜선, 나사 단자 배선, 케이블 실드까지 모두 물릴 수 있으며 PC에서 데이터선 모드와 실드 모드를 원격으로 바꿉니다.",
    kicadModel: {
      source: "procedural",
      glbPath: "../../../hw/isn/isn_t4.glb",
      note: "hw/isn/ KiCad 3D 내보내기 생성 시 이 경로로 교체"
    },
    defaultCamera: {
      pos: [12, 13, 17],
      target: [0, 1.1, 0]
    },
    blocks: [
      {
        id: "isn-connectors",
        name: "양단 접속 및 선택 링크 블록",
        role: "시험 대상 측과 보조 장비 측 모두 차폐 랜 포트(RJ45), 4극 나사 단자대, 2극 실드 단자를 갖추고 대칭 0 Ω 저항으로 사용할 단자를 고릅니다.",
        camera: { pos: [0, 9.5, 13.5], target: [0, 1.2, 3.6] }
      },
      {
        id: "isn-network",
        name: "150 Ω 공통모드 임피던스·분배망 블록",
        role: "4선에 대칭 배치한 402 Ω 정밀 저항과 100 nF 커패시터로 등가 100.5 Ω을 만들어, 계측기 50 Ω과 합쳐 표준 150 ± 20 Ω 조건과 약 1/3 분배비를 맞춥니다.",
        camera: { pos: [-8.5, 8.5, 6.2], target: [-3.9, 1.1, -1.2] }
      },
      {
        id: "isn-choke",
        name: "보조 장비 측 공통모드 초크 블록",
        role: "보조 장비(PC·스위치) 쪽에 2.2 mH 공통모드 초크 2개를 두어 외부 노이즈 유입을 막고, 비교 시험용 0 Ω 우회 자리를 함께 마련합니다.",
        camera: { pos: [9.0, 8.5, 6.2], target: [4.0, 1.2, -1.2] }
      },
      {
        id: "isn-shield-relay",
        name: "데이터선·실드 모드 전환 블록",
        role: "고주파 릴레이 2개와 200 Ω 2 W 병렬 실드 결합 저항(100 Ω)으로 데이터선과 실드 모드를 전환하며, 쓰지 않는 경로는 50 Ω으로 안전 종단합니다.",
        camera: { pos: [5.5, 8.5, 8.5], target: [0, 1.2, 0.4] }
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

      // 2) Frameless ISN_T4 PCB (exact P3 size 145 x 100 mm, 8 mm M3 standoffs)
      var board = PARTS.createBoard({
        wMm: 145,
        dMm: 100,
        thicknessMm: 1.6,
        maskColor: 0x145345,
        standoffHeightMm: 8,
        silkTitle: "ISN T4 145×100",
        silkWarn: "PoE 금지"
      });
      group.add(board);
      var topY = (board.userData && board.userData.boardTopY) || 0.96;

      // 3) Subtle block-zone overlays (no overlap, clear standoff clearance)
      var zoneEutConn = PARTS.createBlockZone(44, 30, 0x197d71);
      zoneEutConn.position.set(-4.0, topY + 0.012, 3.1);
      group.add(zoneEutConn);

      var zoneAeConn = PARTS.createBlockZone(44, 30, 0x197d71);
      zoneAeConn.position.set(4.0, topY + 0.012, 3.1);
      group.add(zoneAeConn);

      var zoneNet = PARTS.createBlockZone(46, 48, 0x2d8a7e);
      zoneNet.position.set(-3.9, topY + 0.012, -1.3);
      group.add(zoneNet);

      var zoneChoke = PARTS.createBlockZone(44, 48, 0xcf752d);
      zoneChoke.position.set(4.0, topY + 0.012, -1.3);
      group.add(zoneChoke);

      var zoneRelay = PARTS.createBlockZone(27, 70, 0x4b7485);
      zoneRelay.position.set(0.0, topY + 0.012, -0.1);
      group.add(zoneRelay);

      // ----------------------------------------------------------------------
      // BLOCK 1: isn-connectors (front +Z edge aligned + symmetric 0 ohm links)
      // ----------------------------------------------------------------------
      // Left front (EUT / 시험 대상 측)
      var eutRj45 = PARTS.createRJ45();
      eutRj45.position.set(-5.1, topY, 4.0);
      registerPart(eutRj45, {
        id: "eut-rj45",
        name: "시험 대상 측 차폐 랜 포트 (RJ45 · RJHSE5380)",
        role: "시험 대상 장비(크레인 센서 등)의 100메가 이더넷 랜선을 직접 꽂는 비자성 차폐 커넥터입니다.",
        caution: "이더넷 전원 공급(PoE)이 켜진 장비는 절대 연결하지 마세요.",
        blockId: "isn-connectors"
      });

      var eutTb4 = PARTS.createScrewTB(4, 3.5);
      eutTb4.position.set(-3.3, topY, 4.2);
      registerPart(eutTb4, {
        id: "eut-tb-4p",
        name: "시험 대상 측 4극 나사 단자대 (1984633)",
        role: "랜 플러그가 없는 2쌍(4선) 직접 배선 케이블을 나사로 고정해 연결하는 3.5 mm 간격 단자대입니다.",
        caution: "랜 포트와 동시에 쓰지 말고 대칭 0 Ω 선택 저항으로 한쪽만 활성화하세요.",
        blockId: "isn-connectors"
      });

      var eutShieldTb = PARTS.createScrewTB(2, 5.08);
      eutShieldTb.position.set(-1.9, topY, 4.2);
      registerPart(eutShieldTb, {
        id: "eut-tb-shield",
        name: "시험 대상 측 2극 실드 단자 (1729128)",
        role: "차폐 케이블의 금속 편조 실드선을 물리면 실드 모드에서 차폐선 노이즈를 바로 측정할 수 있습니다.",
        caution: "접지 루프가 생기지 않도록 시험 절차에 맞춰 실드 연결 길이를 짧게 유지하세요.",
        blockId: "isn-connectors"
      });

      // Center front (RF measurement port SMA)
      var rfSma = PARTS.createSMA();
      rfSma.position.set(0.0, topY, 4.85);
      registerPart(rfSma, {
        id: "rf-sma-port",
        name: "50 Ω 고주파 측정 포트 (SMA · 142-0701-851)",
        role: "150 Ω 분배망 또는 실드 결합 경로에서 뽑아낸 노이즈 신호를 감쇠기·리미터와 계측기로 내보내는 출력 포트입니다.",
        caution: "처음 연결할 때는 반드시 외부 20 dB 감쇠기 2개와 외장 리미터를 거쳐 계측기에 연결하세요.",
        blockId: "isn-connectors"
      });

      // Right front (AE / 보조 장비 측 — mirror symmetric)
      var aeShieldTb = PARTS.createScrewTB(2, 5.08);
      aeShieldTb.position.set(1.9, topY, 4.2);
      registerPart(aeShieldTb, {
        id: "ae-tb-shield",
        name: "보조 장비 측 2극 실드 단자 (1729128)",
        role: "보조 장비(스위치·PC) 쪽 차폐 케이블의 실드선을 연결하는 5.08 mm 나사 단자입니다.",
        caution: "보조 장비 쪽 노이즈가 실드를 타고 들어오지 않는지 확인하세요.",
        blockId: "isn-connectors"
      });

      var aeTb4 = PARTS.createScrewTB(4, 3.5);
      aeTb4.position.set(3.3, topY, 4.2);
      registerPart(aeTb4, {
        id: "ae-tb-4p",
        name: "보조 장비 측 4극 나사 단자대 (1984633)",
        role: "보조 장비 측 이더넷 선을 직접 배선할 때 사용하는 3.5 mm 간격 4극 단자대입니다.",
        caution: "랜 포트와 중복 연결되지 않게 0 Ω 선택 저항 실장 상태를 확인하세요.",
        blockId: "isn-connectors"
      });

      var aeRj45 = PARTS.createRJ45();
      aeRj45.position.set(5.1, topY, 4.0);
      registerPart(aeRj45, {
        id: "ae-rj45",
        name: "보조 장비 측 차폐 랜 포트 (RJ45 · RJHSE5380)",
        role: "통신 상대방인 보조 스위치나 시험용 컴퓨터의 랜선을 꽂는 차폐 커넥터입니다.",
        caution: "스위치 포트의 이더넷 전원 공급(PoE) 기능이 꺼져 있는지 먼저 확인하세요.",
        blockId: "isn-connectors"
      });

      // Symmetric 0 ohm 1206 selector jumper banks (EUT side & AE side)
      var eutJumpers = new THREE.Group();
      var eutLinkXs = [-5.65, -5.28, -4.92, -4.55, -3.85, -3.48, -3.12, -2.75];
      for (var ej = 0; ej < eutLinkXs.length; ej++) {
        var rEut = PARTS.createPassive("1206", ej < 4 ? 0x20272c : 0x7c878e);
        rEut.position.set(eutLinkXs[ej], topY, 2.45);
        rEut.rotation.y = Math.PI / 2;
        eutJumpers.add(rEut);
      }
      registerPart(eutJumpers, {
        id: "eut-zero-links",
        name: "시험 대상 측 대칭 0 Ω 선택 저항 (1206 ×8)",
        role: "차폐 랜 포트(RJ45) 4선과 4극 나사 단자대 4선 중 실제로 사용할 한쪽 커넥터만 대칭 길이를 맞춰 연결합니다.",
        caution: "양쪽 커넥터에 0 Ω 저항을 동시에 붙이면 잔여 배선(스터브)이 생겨 100메가 통신 품질이 떨어집니다.",
        blockId: "isn-connectors"
      });

      var aeJumpers = new THREE.Group();
      var aeLinkXs = [2.75, 3.12, 3.48, 3.85, 4.55, 4.92, 5.28, 5.65];
      for (var aj = 0; aj < aeLinkXs.length; aj++) {
        var rAe = PARTS.createPassive("1206", aj >= 4 ? 0x20272c : 0x7c878e);
        rAe.position.set(aeLinkXs[aj], topY, 2.45);
        rAe.rotation.y = Math.PI / 2;
        aeJumpers.add(rAe);
      }
      registerPart(aeJumpers, {
        id: "ae-zero-links",
        name: "보조 장비 측 대칭 0 Ω 선택 저항 (1206 ×8)",
        role: "보조 장비 측 랜 포트와 4극 나사 단자대 중 사용할 단자만 선택해 공통모드 초크 경로로 이어 줍니다.",
        caution: "차동 쌍의 대칭성이 무너지지 않도록 4선 모두 같은 위치로 선택하세요.",
        blockId: "isn-connectors"
      });

      // ----------------------------------------------------------------------
      // BLOCK 2: isn-network (16x 402 ohm 0.1% 1206 + 4x 100 nF C0G 1206)
      // ----------------------------------------------------------------------
      var rowZs = [-2.85, -1.85, -0.85, 0.15];
      var colXs = [-5.55, -4.80, -4.05, -3.30];

      var resBank = new THREE.Group();
      for (var rIdx = 0; rIdx < rowZs.length; rIdx++) {
        var rz = rowZs[rIdx];
        // Trace from EUT side across resistor row to coupling cap
        addCopperTrace(THREE, group, -5.85, rz, -2.00, rz, topY, 0.65, 0xcfa452);
        for (var cIdx = 0; cIdx < colXs.length; cIdx++) {
          var res402 = PARTS.createPassive("1206", 0x1b3a57);
          res402.position.set(colXs[cIdx], topY, rz);
          resBank.add(res402);
        }
      }
      registerPart(resBank, {
        id: "network-402r-array",
        name: "402 Ω 정밀 박막 저항 배열 (RG3216P · 1206 ×16)",
        role: "0.1% 정밀도의 402 Ω 박막 저항을 4선 대칭으로 배치해 공통모드 등가 100.5 Ω을 구현하고 선간 불균형을 최소화합니다.",
        caution: "고정밀 0.1% 저항이 손상되지 않도록 과전압이나 이더넷 전원 공급(PoE)을 인가하지 마세요.",
        blockId: "isn-network"
      });

      var capBank = new THREE.Group();
      for (var kIdx = 0; kIdx < rowZs.length; kIdx++) {
        var cap100n = PARTS.createPassive("1206", 0xc49a62);
        cap100n.position.set(-2.35, topY, rowZs[kIdx]);
        capBank.add(cap100n);
      }
      // Common summing node vertical bus & trace into Relay 1
      addCopperTrace(THREE, group, -1.95, rowZs[0], -1.95, rowZs[3], topY, 0.9, 0xd8b15e);
      addCopperTrace(THREE, group, -1.95, -0.5, -0.45, -0.5, topY, 0.9, 0xd8b15e);

      registerPart(capBank, {
        id: "network-100nf-caps",
        name: "100 nF C0G 결합 커패시터 ×4 (GRM31C5C2A104JA01L)",
        role: "4선의 직류 성분은 막고 150 kHz 이상 공통모드 고주파 노이즈만 공통 노드로 깔끔하게 모으는 온도 안정형 커패시터입니다.",
        caution: "직류 차단과 주파수 평탄도를 위해 일반 세라믹 커패시터가 아닌 온도 안정형(100 V C0G) 정품을 유지하세요.",
        blockId: "isn-network"
      });

      // ----------------------------------------------------------------------
      // BLOCK 3: isn-choke (2x Wurth 744272222 10x8.7mm + 0 ohm bypass pads)
      // ----------------------------------------------------------------------
      var chokePair1 = PARTS.createInductorChip(10, 8.7, 5.2, 0x2c3237);
      chokePair1.position.set(3.4, topY, -2.2);
      registerPart(chokePair1, {
        id: "ae-choke-1",
        name: "보조 장비 측 공통모드 초크 1 (송신 쌍 · 744272222)",
        role: "송신 쌍(2선)의 2.2 mH 공통모드 초크로, 차동 이더넷 통신 신호는 그대로 통과시키면서 보조 장비 쪽 외부 노이즈를 차단합니다.",
        caution: "고주파 대칭성이 중요하므로 코어 파손이나 납땜 브리지에 주의하세요.",
        blockId: "isn-choke"
      });

      var chokePair2 = PARTS.createInductorChip(10, 8.7, 5.2, 0x2c3237);
      chokePair2.position.set(3.4, topY, -0.3);
      registerPart(chokePair2, {
        id: "ae-choke-2",
        name: "보조 장비 측 공통모드 초크 2 (수신 쌍 · 744272222)",
        role: "수신 쌍(2선)의 2.2 mH 공통모드 초크로, 스위치·PC에서 흘러들어오는 공통모드 간섭을 억제해 시험 대상 노이즈만 분리합니다.",
        caution: "두 초크 모두 동일 로트와 대칭 배선으로 유지해야 공통·차동 변환 오차가 줄어듭니다.",
        blockId: "isn-choke"
      });

      var bypassPads = new THREE.Group();
      var bypassZs = [-2.45, -1.95, -0.55, -0.05];
      for (var bIdx = 0; bIdx < bypassZs.length; bIdx++) {
        var bp = PARTS.createPassive("1206", 0x869299);
        bp.position.set(5.15, topY, bypassZs[bIdx]);
        bypassPads.add(bp);
      }
      // Traces connecting network side -> chokes -> AE jumper side
      addCopperTrace(THREE, group, 2.0, -2.2, 5.4, -2.2, topY, 0.75, 0xcfa452);
      addCopperTrace(THREE, group, 2.0, -0.3, 5.4, -0.3, topY, 0.75, 0xcfa452);
      addCopperTrace(THREE, group, 5.1, -0.3, 5.1, 2.3, topY, 0.7, 0xcfa452);
      addCopperTrace(THREE, group, 3.4, -2.2, 3.4, 2.3, topY, 0.7, 0xcfa452);

      registerPart(bypassPads, {
        id: "ae-choke-bypass",
        name: "초크 비교 시험용 0 Ω 우회 자리 (1206 ×4 · 기본 미실장)",
        role: "공통모드 초크가 있을 때와 없을 때의 차단 효과를 직접 비교 검증할 수 있도록 마련한 우회 저항 자리입니다.",
        caution: "일반 노이즈 측정 시에는 우회 저항을 비워(미실장) 두어야 초크가 정상 동작합니다.",
        blockId: "isn-choke"
      });

      // ----------------------------------------------------------------------
      // BLOCK 4: isn-shield-relay (2x G6K-2F-RF + 2x 200R 2W 2512 + 50R + CTRL)
      // ----------------------------------------------------------------------
      var relayData = PARTS.createRelay(10.0, 6.5, 5.2, 0xf2eee3);
      relayData.position.set(0.0, topY, -0.5);
      registerPart(relayData, {
        id: "rf-relay-1",
        name: "고주파 모드 전환 릴레이 1 (G6K-2F-RF-DC5)",
        role: "데이터선 150 Ω 분배망의 공통 노드를 측정 포트로 연결하거나, 실드 모드일 때 50 Ω 종단으로 넘기는 고주파 릴레이입니다.",
        caution: "반드시 고주파 신호가 꺼진 상태에서 PC 제어로 전환해 접점을 보호하세요.",
        blockId: "isn-shield-relay"
      });

      var relayShield = PARTS.createRelay(10.0, 6.5, 5.2, 0xf2eee3);
      relayShield.position.set(0.0, topY, 1.2);
      registerPart(relayShield, {
        id: "rf-relay-2",
        name: "고주파 모드 전환 릴레이 2 (G6K-2F-RF-DC5)",
        role: "실드 결합 저항(100 Ω) 경로와 데이터선 경로 중 하나를 골라 전면 50 Ω SMA 측정 포트로 연결합니다.",
        caution: "전원이 꺼지거나 USB가 끊어지면 안전한 기본 종단 상태로 복귀합니다.",
        blockId: "isn-shield-relay"
      });

      var shieldResPair = new THREE.Group();
      var r200L = PARTS.createPassive("2512", 0x23282c);
      r200L.position.set(-0.62, topY, 2.45);
      r200L.rotation.y = Math.PI / 2;
      shieldResPair.add(r200L);

      var r200R = PARTS.createPassive("2512", 0x23282c);
      r200R.position.set(0.62, topY, 2.45);
      r200R.rotation.y = Math.PI / 2;
      shieldResPair.add(r200R);

      registerPart(shieldResPair, {
        id: "shield-200r-pair",
        name: "실드 결합 200 Ω 2 W 저항 ×2 병렬 (CRM2512 · 합산 100 Ω)",
        role: "케이블 실드 단자와 측정 포트(50 Ω) 사이에 200 Ω 2 W 저항 2개를 병렬(100 Ω)로 두어 실드 모드에서도 150 Ω 조건을 맞춥니다.",
        caution: "실드에 강한 과도 전류가 실릴 수 있으므로 2 W 고전력 2512 저항 2개를 병렬 유지하세요.",
        blockId: "isn-shield-relay"
      });

      var term50 = PARTS.createPassive("1206", 0x16324a);
      term50.position.set(0.0, topY, -1.95);
      registerPart(term50, {
        id: "unused-50r-term",
        name: "미선택 경로 50 Ω 안전 종단 저항 (1206)",
        role: "현재 측정하지 않는 경로(데이터선 또는 실드)와 무전원 상태에서 포트를 50 Ω으로 안정적으로 막아 두는 종단 저항입니다.",
        caution: "개방 상태로 방치하면 반사가 커지므로 50 Ω 종단이 정상 납땜되었는지 확인하세요.",
        blockId: "isn-shield-relay"
      });

      var ctrlHeader = createPinHeader2x5(THREE);
      ctrlHeader.position.set(0.0, topY, -4.25);
      registerPart(ctrlHeader, {
        id: "ctrl2-header",
        name: "USB 제어 보드 연결 헤더 (CTRL_2 인터페이스)",
        role: "뒤쪽 USB 제어 보드(CTRL_2)와 연결해 PC에서 릴레이 2개를 제어하고 현재 선택 모드를 읽어 오는 2.54 mm 핀 헤더입니다.",
        caution: "케이블 방향(1번 핀 표식)을 맞춰 꽂고, 연결이 빠진 상태에서는 기본 안전 모드로 유지됩니다.",
        blockId: "isn-shield-relay"
      });

      // Center 50-ohm microstrip traces connecting CTRL -> term -> relays -> SMA
      addCopperTrace(THREE, group, 0.0, -3.9, 0.0, -1.95, topY, 0.65, 0x9aa9b2);
      addCopperTrace(THREE, group, 0.0, -1.95, 0.0, 4.65, topY, 1.05, 0xd8b15e);
      // Shield TB traces into 200R parallel pair
      addCopperTrace(THREE, group, -1.9, 3.8, -0.62, 2.75, topY, 0.85, 0xb7c2c9);
      addCopperTrace(THREE, group, 1.9, 3.8, 0.62, 2.75, topY, 0.85, 0xb7c2c9);

      return { group: group, highlightMap: highlightMap };
    }
  });

  /* --------------------------------------------------------------------------
   * 3. Usage Scene Entry: Ethernet Bench Measurement (540 x 300 mm plate)
   * -------------------------------------------------------------------------- */
  window.GUIDE3D_SCENES.push({
    id: "scene-isn",
    name: "이더넷 통신선 노이즈 측정",
    status: "ready",
    specIds: "I1–I4, I6, S1",
    summary:
      "접지 금속 기준판 위에서 시험 대상(크레인 센서)과 보조 스위치·PC 사이에 이더넷 측정기(ISN T4)를 끼우고, 감쇠기 2개와 외장 리미터를 거쳐 LibreVNA로 바탕 노이즈·데이터선 노이즈·실드 노이즈를 차례로 비교 측정하는 구성입니다.",
    defaultCamera: {
      pos: [0, 25, 36],
      target: [0, 2, 0]
    },
    steps: [
      {
        step: 1,
        title: "시험 대상을 끈 채로 바탕 노이즈 측정",
        desc: "시험 대상 장비(크레인 센서)의 전원을 끈 상태에서 감쇠기 2개와 리미터를 거쳐 측정 경로의 바탕 노이즈를 먼저 기록합니다. 이 기준선이 있어야 통신이 켜졌을 때 올라온 노이즈만 가려낼 수 있습니다.",
        highlightIds: ["cable-rf-1", "attenuator-1", "attenuator-2", "limiter", "cable-rf-2", "librevna"]
      },
      {
        step: 2,
        title: "이더넷 전원 공급 차단 확인 후 통신선 연결",
        desc: "보조 스위치나 컴퓨터의 이더넷 전원 공급(PoE)이 꺼져 있는지 확인한 뒤, 시험 대상 쪽과 보조 장비 쪽에 랜선이나 나사 단자 배선, 필요 시 실드선을 연결합니다.",
        highlightIds: ["ae-switch", "cable-ae-eth", "isn-board", "cable-eut-eth", "cable-shield", "eut-sensor"]
      },
      {
        step: 3,
        title: "통신 정상 동작과 오류 없음 확인",
        desc: "시험 대상 장비를 켜고 통신선 측정기를 끼운 상태에서도 100메가 통신이 끊기지 않고 직결했을 때와 통신 오류 수가 같은지 확인합니다.",
        highlightIds: ["ae-switch", "cable-ae-eth", "isn-board", "cable-eut-eth", "eut-sensor"]
      },
      {
        step: 4,
        title: "데이터선 모드 공통모드 노이즈 측정",
        desc: "컴퓨터에서 제어 보드를 통해 데이터선 모드를 선택하고, 150 Ω 조건에서 측정된 스펙트럼(실제 노이즈의 약 1/3)을 1단계 바탕 노이즈와 비교합니다.",
        highlightIds: ["ctrl-board", "cable-usb", "isn-board", "cable-rf-1", "limiter", "librevna"]
      },
      {
        step: 5,
        title: "실드 모드로 전환해 차폐선 노이즈 확인",
        desc: "고주파 신호가 꺼진 상태에서 컴퓨터로 실드 모드로 바꾼 뒤, 현재 모드를 다시 읽어 확인하고 케이블 실드 쪽 노이즈를 측정합니다.",
        highlightIds: ["ctrl-board", "cable-usb", "cable-shield", "isn-board", "librevna"]
      }
    ],
    build: function (THREE, PARTS) {
      var group = new THREE.Group();
      var highlightMap = {};

      function registerItem(obj, info) {
        PARTS.tagPart(obj, info);
        highlightMap[info.id] = obj;
        group.add(obj);
        return obj;
      }

      // 1) Large brushed metal reference plate (540 x 300 mm, top at y = 0)
      var refPlate = PARTS.createReferencePlate(540, 300);
      group.add(refPlate);

      // 2) Left: Crane Sensor EUT box (95 x 80 x 52 mm) at (-19.5, 0, -2.0)
      var eutBox = PARTS.createInstrumentBox({
        wMm: 95,
        dMm: 80,
        hMm: 52,
        bodyColor: 0xcf752d,
        accentColor: 0x172e33,
        frontText: "크레인 센서 (시험 대상)"
      });
      // Add realistic M12 sensor gland detail on right side (+X)
      var glandMat = new THREE.MeshStandardMaterial({ color: 0xbac3c9, metalness: 0.82, roughness: 0.28 });
      var m12Gland = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.45, 0.9, 16), glandMat);
      m12Gland.rotation.z = Math.PI / 2;
      m12Gland.position.set(5.0, 1.8, 2.2);
      eutBox.add(m12Gland);

      var shieldLug = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.6, 12), glandMat);
      shieldLug.rotation.z = Math.PI / 2;
      shieldLug.position.set(4.9, 1.1, 3.2);
      eutBox.add(shieldLug);

      eutBox.position.set(-19.5, 0, -2.0);
      registerItem(eutBox, {
        id: "eut-sensor",
        name: "시험 대상 장비 (크레인 센서 · EUT)",
        role: "100메가 이더넷 2쌍 통신선과 24 V 전원을 쓰는 실제 크레인 센서 시험 대상입니다.",
        caution: "1단계 바탕 노이즈 측정 시에는 전원을 꺼 두고, 3단계에서 전원을 켜 통신 오류 여부를 확인하세요."
      });

      // 3) Right: Auxiliary Ethernet Switch / PC box (105 x 85 x 46 mm) at (+19.5, 0, -2.0)
      var aeBox = PARTS.createInstrumentBox({
        wMm: 105,
        dMm: 85,
        hMm: 46,
        bodyColor: 0x2b3a42,
        accentColor: 0x197d71,
        frontText: "보조 스위치 · PC"
      });
      aeBox.position.set(19.5, 0, -2.0);
      registerItem(aeBox, {
        id: "ae-switch",
        name: "보조 장비 (이더넷 스위치 · 제어 PC)",
        role: "시험 대상 센서와 100메가 이더넷 통신을 주고받으며, USB로 측정기 모드 전환과 LibreVNA 계측을 함께 제어합니다.",
        caution: "연결 전 스위치 포트의 이더넷 전원 공급(PoE)이 완전히 꺼져 있는지 반드시 확인하세요."
      });

      // 4) Center: ISN T4 board (145 x 100 mm) at (0, 0, -2.0)
      var isnGroup = new THREE.Group();
      var isnBoard = PARTS.createBoard({
        wMm: 145,
        dMm: 100,
        thicknessMm: 1.6,
        maskColor: 0x145345,
        standoffHeightMm: 8,
        silkTitle: "ISN T4 145×100",
        silkWarn: "PoE 금지"
      });
      isnGroup.add(isnBoard);
      var isnTopY = (isnBoard.userData && isnBoard.userData.boardTopY) || 0.96;

      // Key recognizable components on ISN T4 inside bench scene
      var sEutRj = PARTS.createRJ45();
      sEutRj.position.set(-5.1, isnTopY, 4.0);
      isnGroup.add(sEutRj);

      var sEutTb = PARTS.createScrewTB(4, 3.5);
      sEutTb.position.set(-3.3, isnTopY, 4.2);
      isnGroup.add(sEutTb);

      var sEutSh = PARTS.createScrewTB(2, 5.08);
      sEutSh.position.set(-1.9, isnTopY, 4.2);
      isnGroup.add(sEutSh);

      var sSma = PARTS.createSMA();
      sSma.position.set(0.0, isnTopY, 4.85);
      isnGroup.add(sSma);

      var sAeSh = PARTS.createScrewTB(2, 5.08);
      sAeSh.position.set(1.9, isnTopY, 4.2);
      isnGroup.add(sAeSh);

      var sAeTb = PARTS.createScrewTB(4, 3.5);
      sAeTb.position.set(3.3, isnTopY, 4.2);
      isnGroup.add(sAeTb);

      var sAeRj = PARTS.createRJ45();
      sAeRj.position.set(5.1, isnTopY, 4.0);
      isnGroup.add(sAeRj);

      var sChk1 = PARTS.createInductorChip(10, 8.7, 5.2, 0x2c3237);
      sChk1.position.set(3.4, isnTopY, -2.2);
      isnGroup.add(sChk1);

      var sChk2 = PARTS.createInductorChip(10, 8.7, 5.2, 0x2c3237);
      sChk2.position.set(3.4, isnTopY, -0.3);
      isnGroup.add(sChk2);

      var sRel1 = PARTS.createRelay(10.0, 6.5, 5.2, 0xf2eee3);
      sRel1.position.set(0.0, isnTopY, -0.5);
      isnGroup.add(sRel1);

      var sRel2 = PARTS.createRelay(10.0, 6.5, 5.2, 0xf2eee3);
      sRel2.position.set(0.0, isnTopY, 1.2);
      isnGroup.add(sRel2);

      var sNetZs = [-2.85, -1.85, -0.85, 0.15];
      for (var sn = 0; sn < sNetZs.length; sn++) {
        var rSample = PARTS.createPassive("1206", 0x1b3a57);
        rSample.position.set(-4.2, isnTopY, sNetZs[sn]);
        isnGroup.add(rSample);
        var cSample = PARTS.createPassive("1206", 0xc49a62);
        cSample.position.set(-2.35, isnTopY, sNetZs[sn]);
        isnGroup.add(cSample);
      }

      var sHdr = createPinHeader2x5(THREE);
      sHdr.position.set(0.0, isnTopY, -4.25);
      isnGroup.add(sHdr);

      isnGroup.position.set(0.0, 0, -2.0);
      registerItem(isnGroup, {
        id: "isn-board",
        name: "이더넷 통신선 노이즈 측정기 (ISN T4 · 145 × 100 mm)",
        role: "시험 대상과 보조 장비 사이에 들어가 통신을 유지하면서 150 ± 20 Ω 공통모드 조건으로 데이터선 또는 실드 노이즈를 추출합니다.",
        caution: "이더넷 전원 공급(PoE) 금지. 모드 전환은 반드시 고주파 신호가 꺼진 상태에서 수행하세요."
      });

      // 5) Behind ISN: CTRL_2 USB Control Board (60 x 45 mm) at (0, 0, -10.8)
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

      // Short control interconnect ribbon from CTRL_2 front to ISN_T4 rear header
      var ribbon = PARTS.createCable(
        [
          [0.0, ctrlTopY + 0.35, 1.95],
          [0.0, ctrlTopY + 0.75, 3.25],
          [0.0, isnTopY + 0.45, 4.55]
        ],
        1.4,
        0x64748b
      );
      ctrlGroup.add(ribbon);

      ctrlGroup.position.set(0.0, 0, -10.8);
      registerItem(ctrlGroup, {
        id: "ctrl-board",
        name: "USB 제어 보드 (CTRL_2 · 60 × 45 mm)",
        role: "PC와 USB-C 한 가닥으로 연결되어 데이터선 모드와 실드 모드를 전환하고 현재 릴레이 상태를 읽어 주는 공통 제어 보드입니다.",
        caution: "USB 연결이 끊어지면 릴레이 코일이 자동으로 꺼져 안전한 기본 종단 상태로 복귀합니다."
      });

      // 6) Front RF Protection Chain: Attenuator #1 -> Attenuator #2 -> Limiter2 -> LibreVNA
      var att1 = PARTS.createAttenuator("20 dB");
      att1.position.set(-9.4, 1.15, 9.2);
      registerItem(att1, {
        id: "attenuator-1",
        name: "외부 20 dB 감쇠기 1 (첫 연결 보호 1단)",
        role: "예상치 못한 큰 과도 노이즈나 서지가 계측기로 바로 들어가지 않도록 첫 단계에서 신호 세기를 20 dB 낮춥니다.",
        caution: "최초 연결 시에는 감쇠기 2개를 직렬(총 40 dB 이상)로 반드시 거치세요."
      });

      var att2 = PARTS.createAttenuator("20 dB");
      att2.position.set(-4.8, 1.15, 9.2);
      // Short barrel link visually joining Attenuator 1 and Attenuator 2
      var coupler = new THREE.Mesh(
        new THREE.CylinderGeometry(0.24, 0.24, 1.6, 14),
        new THREE.MeshStandardMaterial({ color: 0xd4af37, metalness: 0.88, roughness: 0.25 })
      );
      coupler.rotation.z = Math.PI / 2;
      coupler.position.set(-2.3, 0.0, 0.0);
      att2.add(coupler);
      registerItem(att2, {
        id: "attenuator-2",
        name: "외부 20 dB 감쇠기 2 (첫 연결 보호 2단)",
        role: "1단 감쇠기와 직렬로 합산 40 dB 이상을 확보해 LibreVNA 입력 허용 한도(−5 dBm) 안으로 안전하게 보호합니다.",
        caution: "감쇠가 부족하면 LibreVNA 입력단이 손상될 수 있으므로 1단계 바탕 노이즈 때부터 장착해 두세요."
      });

      // Limiter2 board (38 x 55 mm -> placed 55 mm wide along X, 38 mm deep along Z)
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

      // Protective GDT + 2512 pads + diode array on Limiter2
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

      // Short coax link from Attenuator 2 right end into Limiter2 left SMA
      var limInLink = PARTS.createCable(
        [
          [-4.7, limTopY + 0.2, 0.0],
          [-3.8, limTopY + 0.2, 0.0],
          [-2.9, limTopY + 0.2, 0.0]
        ],
        1.8,
        0x1d2226
      );
      limGroup.add(limInLink);

      limGroup.position.set(1.8, 0, 9.2);
      registerItem(limGroup, {
        id: "limiter",
        name: "외장 리미터 보드 (Limiter2 · 38 × 55 mm)",
        role: "방전관과 고속 보호 다이오드, 감쇠 패드로 순간적인 고압 펄스를 잘라내어 계측기 입력을 이중으로 지킵니다.",
        caution: "보드에 '증폭기 직결 금지'가 인쇄되어 있습니다. 고출력 증폭기 출력에 바로 물리지 마세요."
      });

      // LibreVNA analyzer box (120 x 78 x 34 mm) at (+18.2, 0, +9.2)
      var vnaBox = PARTS.createInstrumentBox({
        wMm: 120,
        dMm: 78,
        hMm: 34,
        bodyColor: 0x172e33,
        accentColor: 0x197d71,
        frontText: "LibreVNA (스펙트럼 입력)"
      });
      var vnaSma = PARTS.createSMA();
      vnaSma.position.set(-6.1, 1.4, 0.0);
      vnaSma.rotation.y = -Math.PI / 2;
      vnaBox.add(vnaSma);

      vnaBox.position.set(18.2, 0, 9.2);
      registerItem(vnaBox, {
        id: "librevna",
        name: "스펙트럼 분석기 (LibreVNA · 스펙트럼 모드)",
        role: "ISN 측정 포트에서 나온 노이즈 신호를 주파수별 스펙트럼으로 읽어 1단계 바탕 노이즈와 비교 분석합니다.",
        caution: "스펙트럼 분석 입력 권장 한도는 −5 dBm(절대 최대 +10 dBm)입니다. 반드시 감쇠기 2개와 리미터를 거쳐 연결하세요."
      });

      // ----------------------------------------------------------------------
      // 7) Bench Cables (clean smooth 3D arches, zero intersections)
      // ----------------------------------------------------------------------
      // AE blue Ethernet cable (ISN right-front RJ45 -> AE switch left-front)
      var cableAeEth = PARTS.createCable(
        [
          [5.1, 1.45, 2.3],
          [6.8, 1.55, 4.0],
          [10.8, 1.45, 3.6],
          [13.4, 1.65, 1.6],
          [14.3, 1.75, 0.2]
        ],
        2.6,
        0x2563eb
      );
      registerItem(cableAeEth, {
        id: "cable-ae-eth",
        name: "보조 장비 측 이더넷 랜선 (파란색)",
        role: "ISN T4의 오른쪽 보조 장비 포트와 스위치·PC를 연결해 100메가 통신 링크를 이어 줍니다.",
        caution: "연결 전 스위치 포트의 이더넷 전원 공급(PoE)이 꺼져 있는지 확인하세요."
      });

      // EUT blue Ethernet cable (ISN left-front RJ45 -> Crane sensor EUT right)
      var cableEutEth = PARTS.createCable(
        [
          [-5.1, 1.45, 2.3],
          [-6.8, 1.55, 4.1],
          [-10.8, 1.5, 3.7],
          [-13.4, 1.75, 1.6],
          [-14.5, 1.8, 0.2]
        ],
        2.6,
        0x2563eb
      );
      registerItem(cableEutEth, {
        id: "cable-eut-eth",
        name: "시험 대상 측 이더넷 랜선 (파란색)",
        role: "크레인 센서 시험 대상과 ISN T4 왼쪽 시험 대상 포트를 연결해 통신선 노이즈를 측정기로 전달합니다.",
        caution: "직결했을 때와 비교해 100메가 통신 속도 유지와 오류 수 차이가 0인지 3단계에서 확인하세요."
      });

      // Shield lead (grey braided wire: ISN left shield TB -> Crane sensor shield lug)
      var cableShield = PARTS.createCable(
        [
          [-1.9, 1.35, 2.5],
          [-3.8, 1.1, 5.2],
          [-9.5, 1.0, 5.4],
          [-13.4, 1.05, 3.2],
          [-14.6, 1.1, 1.2]
        ],
        1.6,
        0x94a3b8
      );
      registerItem(cableShield, {
        id: "cable-shield",
        name: "케이블 실드 연결선 (회색)",
        role: "차폐 케이블의 금속 실드를 ISN 실드 단자에 연결해 5단계 실드 모드에서 차폐선 노이즈를 측정할 수 있게 합니다.",
        caution: "실드가 없는 비차폐 케이블을 시험할 때는 생략하며, 연결 시 선을 불필요하게 길게 감아 두지 마세요."
      });

      // USB-C control cable (CTRL_2 right USB-C -> AE PC rear port)
      var cableUsb = PARTS.createCable(
        [
          [3.0, 1.15, -11.0],
          [8.5, 1.2, -11.4],
          [14.5, 1.45, -10.0],
          [17.8, 1.75, -6.2]
        ],
        2.0,
        0x22262b
      );
      registerItem(cableUsb, {
        id: "cable-usb",
        name: "PC 제어용 USB-C 케이블",
        role: "컴퓨터에서 CTRL_2 보드로 전원을 공급하고 문자 명령으로 데이터선/실드 모드 전환과 상태 읽기를 수행합니다.",
        caution: "윈도우·리눅스에서 드라이버 없이 바로 인식됩니다. 측정 중 케이블이 빠지지 않게 정리하세요."
      });

      // RF Coax Cable #1 (ISN center front SMA -> Attenuator #1 left input)
      var cableRf1 = PARTS.createCable(
        [
          [0.0, 1.25, 3.1],
          [-0.6, 1.25, 5.6],
          [-5.6, 1.2, 6.8],
          [-11.8, 1.15, 7.6],
          [-11.2, 1.15, 9.2]
        ],
        2.1,
        0x181c20
      );
      registerItem(cableRf1, {
        id: "cable-rf-1",
        name: "측정 포트 동축 케이블 1 (ISN → 감쇠기 1)",
        role: "ISN T4 전면 50 Ω SMA 포트에서 뽑아낸 노이즈 신호를 첫 번째 20 dB 외부 감쇠기로 전달하는 50 Ω 동축선입니다.",
        caution: "SMA 커넥터를 손으로 끝까지 균일하게 조여 접촉 불량이나 외부 노이즈 유입을 막으세요."
      });

      // RF Coax Cable #2 (Limiter2 right SMA -> LibreVNA left SMA)
      var cableRf2 = PARTS.createCable(
        [
          [4.8, 1.25, 9.2],
          [7.4, 1.35, 9.2],
          [10.0, 1.4, 9.2],
          [12.0, 1.4, 9.2]
        ],
        2.1,
        0x181c20
      );
      registerItem(cableRf2, {
        id: "cable-rf-2",
        name: "계측기 입력 동축 케이블 2 (리미터 → LibreVNA)",
        role: "감쇠기 2개와 외장 리미터로 안전하게 낮춘 고주파 신호를 LibreVNA 분석기 입력 단자로 연결합니다.",
        caution: "1단계 바탕 노이즈 측정과 4·5단계 본 측정에서 같은 케이블·경로를 그대로 유지해야 정확히 비교됩니다."
      });

      return { group: group, highlightMap: highlightMap };
    }
  });
})();
