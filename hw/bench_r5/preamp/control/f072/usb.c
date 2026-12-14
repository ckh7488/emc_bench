#include "tusb.h"

/* TinyUSB demonstration IDs, for this isolated bench only. */
static tusb_desc_device_t const device = {
    .bLength = sizeof(tusb_desc_device_t), .bDescriptorType = TUSB_DESC_DEVICE,
    .bcdUSB = 0x0200, .bDeviceClass = TUSB_CLASS_MISC,
    .bDeviceSubClass = MISC_SUBCLASS_COMMON, .bDeviceProtocol = MISC_PROTOCOL_IAD,
    .bMaxPacketSize0 = CFG_TUD_ENDPOINT0_SIZE, .idVendor = 0xcafe, .idProduct = 0x4001,
    .bcdDevice = 0x0504, .iManufacturer = 1, .iProduct = 2, .bNumConfigurations = 1
};
static uint8_t const config[] = {
    TUD_CONFIG_DESCRIPTOR(1, 2, 0, TUD_CONFIG_DESC_LEN+TUD_CDC_DESC_LEN, 0, 500),
    TUD_CDC_DESCRIPTOR(0, 0, 0x81, 8, 0x02, 0x82, 64)
};
uint8_t const *tud_descriptor_device_cb(void) { return (uint8_t const *)&device; }
uint8_t const *tud_descriptor_configuration_cb(uint8_t index) {
    return index==0 ? config : NULL;
}
uint16_t const *tud_descriptor_string_cb(uint8_t i, uint16_t lang) {
    (void)lang;
    static uint16_t text[32];
    static const char *labels[] = {"", "EMC Bench", "16 R5.4"};
    uint8_t n=0;
    if (i==0) text[++n]=0x0409;
    else if (i<3) {
        while (n<31 && labels[i][n]) { text[1+n]=(uint8_t)labels[i][n]; ++n; }
    } else return NULL;
    text[0]=(TUSB_DESC_STRING<<8) | (2*n+2);
    return text;
}
