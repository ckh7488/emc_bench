/* STM32F072CBT6, R5.4. No RF detector or contact-position feedback. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "stm32f0xx.h"
#include "tusb.h"
#include "amp.h"

static volatile uint32_t ticks;
static bool armed, measuring;
static uint32_t last_keep;
static struct AmpState state;

void SysTick_Handler(void) { ++ticks; }
uint32_t tusb_time_millis_api(void) { return ticks; }
void USB_IRQHandler(void) { tud_int_handler(0); }
static void disarm(void) { armed=false; measuring=false; }
void tud_umount_cb(void) { disarm(); }
void tud_suspend_cb(bool remote) { (void)remote; disarm(); }
void tud_cdc_line_state_cb(uint8_t itf, bool dtr, bool rts) {
    (void)itf; (void)rts;
    if (!dtr) disarm();
}
static void init_board(void) {
    RCC->AHBENR |= RCC_AHBENR_GPIOAEN | RCC_AHBENR_GPIOBEN;
    GPIOB->BSRR=amp_bsrr(0);
    GPIOB->MODER=(GPIOB->MODER & ~0x00f0003fu) | 0x00500015u;
    GPIOA->MODER |= 0xffu;
    IWDG->KR=0xcccc;
    IWDG->KR=0x5555;
    IWDG->PR=2;
    IWDG->RLR=249;
    while (IWDG->SR) {}
    IWDG->KR=0xaaaa;
    FLASH->ACR=FLASH_ACR_PRFTBE | FLASH_ACR_LATENCY;
    RCC->CR2 |= RCC_CR2_HSI48ON | RCC_CR2_HSI14ON;
    const uint32_t ready=RCC_CR2_HSI48RDY | RCC_CR2_HSI14RDY;
    while ((RCC->CR2 & ready)!=ready) {}
    RCC->CFGR=RCC_CFGR_SW_HSI48;
    while ((RCC->CFGR & RCC_CFGR_SWS)!=RCC_CFGR_SWS_HSI48) {}
    SystemCoreClock=48000000;
    SysTick_Config(SystemCoreClock/1000);
    RCC->CFGR3 &= ~RCC_CFGR3_USBSW;
    RCC->APB1ENR |= RCC_APB1ENR_USBEN | RCC_APB1ENR_CRSEN;
    CRS->CFGR=(2u<<28) | (34u<<16) | 47999u;
    CRS->CR |= CRS_CR_AUTOTRIMEN | CRS_CR_CEN;
    RCC->APB2ENR |= RCC_APB2ENR_ADC1EN;
    ADC1_COMMON->CCR |= ADC_CCR_VREFEN;
    ADC1->CR=ADC_CR_ADCAL;
    while (ADC1->CR & ADC_CR_ADCAL) {}
    ADC1->SMPR=7;
    ADC1->CHSELR=15u | (1u<<17);
    ADC1->ISR=ADC_ISR_ADRDY;
    ADC1->CR=ADC_CR_ADEN;
    while (!(ADC1->ISR & ADC_ISR_ADRDY)) {}
}
static bool read_adc(struct AmpInputs *a) {
    static int32_t prev[4];
    static unsigned stable;
    int32_t v[5];
    uint32_t t=ticks;
    ADC1->ISR=ADC_ISR_OVR | ADC_ISR_EOS;
    ADC1->CR |= ADC_CR_ADSTART;
    for (int i=0;i<5;++i) {
        while (!(ADC1->ISR & ADC_ISR_EOC)) {
            if (ticks-t>=2) return false;
        }
        v[i]=ADC1->DR;
    }
    if ((ADC1->ISR & ADC_ISR_OVR) || !(ADC1->ISR & ADC_ISR_EOS) || !v[4]) return false;
    const int32_t supply=3300 * (int32_t)*(const uint16_t *)0x1ffff7ba / v[4];
    if (supply<2950 || supply>3600) return false;
    bool close=true;
    for (int i=0;i<4;++i) {
        if (v[i]>=4094) return false;
        v[i]=(v[i]*supply*133 + 67567)/(4095*33);
        int32_t delta=v[i]-prev[i];
        if (delta>80 || delta< -80) close=false;
        prev[i]=v[i];
    }
    stable=close ? (stable<5 ? stable+1 : 5) : 0;
    a->rails_stable=stable>=5;
    a->v9=v[0]; a->post=v[1]; a->boost=v[2]; a->v5=v[3];
    return true;
}
static void report(struct AmpInputs a) {
    static const char *const stage[]={"BYPASS","SWITCH_WAIT","BOOST_WAIT","BIAS_WAIT",
        "RELAY_WAIT","AMP","RELAY_OFF","BIAS_OFF","BOOST_OFF","TRIP"};
    char msg[112];
    int n=snprintf(msg,sizeof(msg),"%s arm=%d meas=%d pending=%d adc=%d mV=%ld,%ld,%ld,%ld\r\n",
        stage[state.stage],armed,measuring,state.stop_pending,a.adc_fresh,
        (long)a.v5,(long)a.boost,(long)a.v9,(long)a.post);
    if (n>0 && n<(int)sizeof(msg) && tud_cdc_write_available()>=(unsigned)n) {
        tud_cdc_write(msg,(unsigned)n);
        tud_cdc_write_flush();
    }
}
static char command(void) {
    static char buf[20];
    static unsigned n;
    static bool bad;
    if (!tud_cdc_connected() || tud_suspended()) { n=0; bad=false; return 0; }
    while (tud_cdc_available()) {
        int c=tud_cdc_read_char();
        if (c=='\n') {
            buf[n]=0; n=0;
            if (bad) { bad=false; return 'X'; }
            const char *const cmds[]={"ARM DUMMY 500","KEEP","START","STOP","MEASURE","END","CLEAR","TRIP","STATUS"};
            for (unsigned i=0;i<9;++i) if (!strcmp(buf,cmds[i])) return "AKTSMECR?"[i];
            return 'X';
        }
        if (c=='\r') continue;
        if (c<32 || n>=sizeof(buf)-1) bad=true;
        else buf[n++]=(char)c;
    }
    return 0;
}
int main(void) {
    init_board();
    amp_reset(&state,ticks);
    tusb_init();
    uint32_t last=ticks;
    for (;;) {
        tud_task();
        uint32_t now=ticks;
        if (now==last) continue;
        struct AmpInputs a={0};
        a.adc_fresh=read_adc(&a) && now-last<=2;
        last=now;
        bool connected=tud_mounted() && !tud_suspended() && tud_cdc_connected();
        if (!connected || now-last_keep>=500) disarm();
        char cmd=command();
        if (cmd=='A' && connected && state.stage==BYPASS && a.adc_fresh) {
            armed=true; last_keep=now;
        }
        if (cmd=='K' && armed) last_keep=now;
        if (cmd=='M' && armed && state.stage==AMP) measuring=true;
        if (cmd=='E') measuring=false;
        a.usb_power_ok=connected;
        a.bench_ready=armed;
        a.measuring=measuring;
        a.request=cmd=='T';
        a.stop=cmd=='S';
        a.clear=cmd=='C';
        a.emergency=cmd=='R' || cmd=='X' || !a.adc_fresh;
        enum AmpStage prior=state.stage;
        uint32_t pins=amp_step(&state,a,now);
        GPIOB->BSRR=amp_bsrr(pins);
        if (state.stage==TRIP || (state.stage==BYPASS && (prior!=BYPASS || a.stop || a.clear || a.request))) disarm();
        if (cmd && cmd!='K') report(a);
        IWDG->KR=0xaaaa;
    }
}
