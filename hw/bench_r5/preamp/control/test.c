#include <assert.h>
#include <stdio.h>
#include "amp.h"
static struct AmpInputs a;
static struct AmpState state;
static uint32_t now;
static const uint32_t sw=RF_POWER, boost=RF_POWER|BOOST_CMD, bias=RF_POWER|BOOST_CMD|BIAS_EN;
static void check(uint32_t ms,enum AmpStage stage,uint32_t pins) {
    now+=ms;
    uint32_t v=amp_step(&state,a,now);
    if(state.stage!=stage) fprintf(stderr,"t=%u expected %d got %d\n",now,stage,state.stage);
    assert(state.stage==stage);
    assert((v&POWER_MASK)==pins);
    assert(((v&LED)!=0)==(stage==TRIP));
    uint32_t reg=amp_bsrr(v);
    assert((reg>>16)==((POWER_MASK|LED)&~v) && (reg&65535u)==v);
}
static void start(void) {
    a=(struct AmpInputs){.request=true,.usb_power_ok=true,.bench_ready=true,.adc_fresh=true,
        .rails_stable=true,.v5=4800};
    amp_reset(&state,now);
    check(1,BYPASS,0);
    a.request=false;check(1,BYPASS,0);a.request=true;check(1,SWITCH_WAIT,sw);
}
static void active(void) {
    start();
    check(19,SWITCH_WAIT,sw);check(1,BOOST_WAIT,boost);
    a.boost=10000;check(30,BIAS_WAIT,bias);a.v9=8632;a.post=5073;check(50,RELAY_WAIT,POWER_MASK);check(30,AMP,POWER_MASK);
}
int main(void) {
    now=UINT32_MAX-31u;
    active();
    a.stop=true;a.measuring=true;check(1,AMP,POWER_MASK);
    a.stop=false;a.measuring=false;check(1,RELAY_OFF,bias);check(30,BIAS_OFF,boost);check(20,BOOST_OFF,sw);
    check(20,BYPASS,0);a.stop=false;check(1,BYPASS,0);
    active();a.usb_power_ok=false;check(1,TRIP,0);a.usb_power_ok=true;
    a.clear=true;check(125,TRIP,0);a.request=false;check(1,TRIP,0);
    a.clear=false;check(1,TRIP,0);a.clear=true;check(1,TRIP,0);
    a.clear=false;a.boost=a.v9=a.post=0;check(1,TRIP,0);a.clear=true;check(1,BYPASS,0);
    a.clear=false;a.request=true;a.bench_ready=false;check(1,BYPASS,0);
    a.bench_ready=true;check(1,BYPASS,0);
    active();a.emergency=true;a.measuring=true;check(1,TRIP,0);
    active();a.adc_fresh=false;check(1,TRIP,0);
    active();a.post=4240;check(1,TRIP,0);
    active();a.boost=9200;check(1,TRIP,0);
    active();a.bench_ready=false;check(1,TRIP,0);
    active();amp_reset(&state,now);check(1,BYPASS,0);
    start();a.measuring=true;check(1,TRIP,0);
    start();check(20,BOOST_WAIT,boost);a.rails_stable=false;check(50,BOOST_WAIT,boost);check(451,TRIP,0);
    start();check(20,BOOST_WAIT,boost);a.boost=11000;check(1,TRIP,0);
    start();a.stop=true;check(1,BYPASS,0);
    start();check(20,BOOST_WAIT,boost);a.stop=true;check(1,BOOST_OFF,sw);
    start();check(20,BOOST_WAIT,boost);a.boost=10000;check(30,BIAS_WAIT,bias);a.v9=8632;a.post=5073;a.stop=true;check(1,BIAS_OFF,boost);
    start();check(20,BOOST_WAIT,boost);a.boost=10000;check(30,BIAS_WAIT,bias);a.v9=8632;a.post=5073;a.post=4300;check(1,TRIP,0);
    active();a.v5=5400;check(1,TRIP,0);check(125,TRIP,0);check(125,TRIP,0);
    amp_reset(&state,now);a.adc_fresh=false;a.usb_power_ok=false;check(1,BYPASS,0);
    a.adc_fresh=true;a.v5=4100;check(1,TRIP,0);
    a.v5=4800;a.boost=a.v9=a.post=0;a.usb_power_ok=true;check(1,TRIP,0);
    a.request=false;a.clear=true;check(1,BYPASS,0);
    check(500,BYPASS,0);
    active();a.stop=true;check(1,RELAY_OFF,bias);a.boost=11000;check(1,TRIP,0);
    a.request=a.stop=false;a.clear=true;check(1,TRIP,0);
    active();a.stop=true;check(1,RELAY_OFF,bias);a.post=2500;check(1,TRIP,0);
    active();a.stop=true;check(1,RELAY_OFF,bias);check(30,BIAS_OFF,boost);
    a.post=2500;check(1,TRIP,0);
    start();a.stop=true;check(1,BYPASS,0);a.boost=11000;a.stop=false;check(1,TRIP,0);
    active();a.stop=true;a.measuring=true;check(1,AMP,POWER_MASK);
    a.stop=false;check(1,AMP,POWER_MASK);a.emergency=true;check(1,TRIP,0);
    puts("PASS boot hold, fresh request, starts, stop, measure lock, USB loss, manual reset, normal LED off, steady red trip only, emergency, ADC, bias, boost, timeout, rollover and GPIO mask");
}
