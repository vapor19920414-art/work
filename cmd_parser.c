#include "cmd_parser.h"
#include <string.h>
#include <stdlib.h>
#include "fibo_opencpu.h"
#include "orb_log_ext.h"

#include "orb_ext_flash_config.h"
#include "cmd_se/at2_se.h"
#include "cmd_light/at2_light.h"
#include "cmd_audio/at2_audio.h"
#include "cmd_bms/at2_bms.h"
#include "cmd_display/at2_display.h"
#include "cmd_dtof/at2_dtof.h"
#include "cmd_system/at2_system.h"
#include "cmd_nfc/at2_nfc.h"
#include "cmd_aging/at2_aging.h"
#include "cmd_press_test/at2_flash.h"
#include "cmd_wifi/at2_wifi.h"
#include "orb_wifi.h"
#include "wifi/wifi_aging_test.h"
#include "cmd_test_cases/at2_test_cases.h"
#include "cmd_test_cases/at2_ble_test_case.h"

/**
 * 消息表格映射结构
 */
typedef struct _msg_table_
{
    const char *cmd;
    int (*perform)(CMD *cmd, char *out);
} msg_table;

/**
 * 消息预处理
 */
typedef struct _msg_pre_transform_
{
    const char *header;
    int (*pretransform)(atDevice_t *th, char *msg);
} msg_pretransform;

static int at_pretransform(atDevice_t *th, char *msg);
static int at2_pretransform(atDevice_t *th, char *msg);

/**
 * 消息预处理
 */
static msg_pretransform pre_transform_tables[] =
    {
        {"AT+", at_pretransform},
        {"AT2+", at2_pretransform},
};

/**
 * 消息表格
 */
static msg_table tables[] =
    {
        // audio 音频
        {"AT2+AUDIO_PLAY", at2_audio_play}, // 播放内置为buffer数据的指定名称的音频(AT2+AUDIO_PLAY=zfbdz)
        {"AT2+AUDIO_PLAY_FILE", at2_audio_play_by_path}, // 播放文件(AT2+AUDIO_PLAY_FILE=/prepack/zhifubaodaozhang.mp3)
        {"AT2+AUDIO_PLAY_FILE_LOOP_TIMES", at2_audio_play_file_loop_times}, // 循环播放多个文件名的音频(AT2+AUDIO_PLAY_FILE_LOOP_TIMES=/prepack/unlock_phone_tap_pay.mp3,/prepack/zhifubaodaozhang.mp3,/prepack/zhifubaoshoukuanchenggong.mp3,4)(最后一个数字是循环次数)
        {"AT2+AUDIO_LOOP_PLAY", at2_audio_loop_play}, // 循环播放内置为buffer数据的音频(AT2+AUDIO_LOOP_PLAY=1)(参数表示循环播放音频的时间 0代表关闭 其他代表时长(h))
        {"AT2+AUDIO_SET_VOL", at2_audio_set_volume}, // 设置音量(AT2+AUDIO_SET_VOL=1,7)
        {"AT2+AUDIO_GET_VOL", at2_audio_get_volume}, // 获取音量(AT2+AUDIO_GET_VOL=1)

        // bms
        {"AT2+BATTERY_INFO", at2_get_battery}, // 获取电池信息(AT2+BATTERY_INFO)
        {"AT2+BATTERY_REG", at2_get_batregquery}, // 获取电池寄存器信息(AT2+BATTERY_REG)
        {"AT2+BATTERY_ENABLECHAGR", at2_set_charg_enable}, // 打开充电(AT2+BATTERY_ENABLECHAGR)
        {"AT2+BATTERY_DISABLECHAGR", at2_set_charg_disable}, //关闭充电(AT2+BATTERY_DISABLECHAGR)
        {"AT2+BMS_SETREG", at2_set_bms_reg}, //自定义设置寄存器(AT2+BMS_SETREG=00,04)数字全部10进制设置
        {"AT2+BMS_GETSINGLEREG", at2_get_singlereg}, //自定义获取寄存器(AT2+BMS_GETSINGLEREG=00)数字全部10进制设置
        {"AT2+BMS_QUICK_DISCHARGE", at2_bms_quick_discharge}, // 快速放电(AT2+BMS_QUICK_DISCHARGE=55)(参数表示快速放电到<=55%电量为止，如果一开始电量低于55%，则充电到55%后停止)
        {"AT2+BMS_SET_AGING_SOC", at2_bms_set_aging_soc}, // 设置老化电池电量设定值(AT2+BMS_SET_AGING_SOC=57,55,50)(参数表示: 快速充放电目标值，老化保电上限，老化保电下限)
        {"AT2+BMS_GET_AGING_SOC", at2_bms_get_aging_soc}, // 获取老化电池电量设定值(AT2+BMS_GET_AGING_SOC)(返回值示例：57,55,50 快速充放电目标值，老化保电上限，老化保电下限)

        // dtof
        {"AT2+DTOF_SET_XTALK_CALI_ON", at2_xtalk_cali_on}, // XTALK校准开(AT2+DTOF_SET_XTALK_CALI_ON)
        {"AT2+DTOF_SET_XTALK_CALI_OFF", at2_xtalk_cali_off}, // XTALK校准关(AT2+DTOF_SET_XTALK_CALI_OFF)
        {"AT2+DTOF_SET_OFFSET_CALI_ON", at2_offset_cali_on}, //OFFSET校准开(AT2+DTOF_SET_OFFSET_CALI_ON)
        {"AT2+DTOF_SET_OFFSET_CALI_OFF", at2_offset_cali_off}, // OFFSET校准关(AT2+DTOF_SET_OFFSET_CALI_OFF)
        {"AT2+DTOF_OFFSET_CALI_CLEAR", at2_offset_cali_clear}, // OFFSET校准清除(AT2+DTOF_OFFSET_CALI_CLEAR)
        {"AT2+DTOF_XTALK_CALI_CLEAR", at2_xtalk_cali_clear}, // XTALK校准清除(AT2+DTOF_XTALK_CALI_CLEAR)
        {"AT2+DTOF_CLEAR_CALI_OFFSET", at2_clear_offset_data}, // 校准前将offset参数清零(AT2+DTOF_CLEAR_CALI_OFFSET)      
        {"AT2+DTOF_GET_SENSOR_ID", at2_get_sensor_id}, // 获取DTOF传感器ID(AT2+DTOF_GET_SENSOR_ID)
        {"AT2+DTOF_GET_DISTANCE", at2_get_distance}, //获取测量距离(AT2+DTOF_GET_DISTANCE)
        {"AT2+DTOF_GET_CALI_DATA", at2_get_cali_data}, //获取DTOF校准参数
        {"AT2+DTOF_SET_ON", at2_tof_on}, //DTOF开(AT2+DTOF_SET_ON)
        {"AT2+DTOF_SET_OFF", at2_tof_off}, //DTOF关(AT2+DTOF_SET_OFF)
        {"AT2+DTOF_GET_EN_FLAG", at2_get_tof_en}, //获取DTOF开关状态(AT2+DTOF_GET_EN_FLAG)
        {"AT2+DTOF_SET_THRESHOLD", at2_set_threshold}, //设置DTOF响应中断有效距离为520mm(AT2+DTOF_SET_THRESHOLD)

        //light
        {"AT2+RING_LIGHT_ON", at2_ring_light_on},   // 呼吸灯开(AT2+RING_LIGHT_ON=26,29,32,35,62,65,68,71,8)(最后一个数字是灯数量)
        {"AT2+RING_LIGHT_OFF", at2_ring_light_off}, // 呼吸灯关(AT2+RING_LIGHT_OFF)
        {"AT2+RING_REDLIGHT_ON", at2_ring_redlight_on},
        {"AT2+RING_REDLIGHT_OFF", at2_ring_redlight_off},
        {"AT2+RING_GREENLIGHT_ON", at2_ring_greenlight_on},
        {"AT2+RING_GREENLIGHT_OFF", at2_ring_greenlight_off},
        {"AT2+RING_BLUELIGHT_ON", at2_ring_bluelight_on},
        {"AT2+RING_BLUELIGHT_OFF", at2_ring_bluelight_off},
        {"AT2+LOGO_LIGHT_ON", at2_logo_light_on}, // LOGO灯开(AT2+LOGO_LIGHT_ON=0,1,2,3,4,5)(最后一个数字是灯数量。兼容旧版，实际没用上)
        {"AT2+LOGO_LIGHT_OFF", at2_logo_light_off}, // LOGO灯关(AT2+LOGO_LIGHT_OFF)
        {"AT2+LIGHT_TEST_ON", at2_light_test_on},   // 灯光测试开(AT2+LIGHT_TEST_ON)
        {"AT2+LIGHT_TEST_OFF", at2_light_test_off}, // 灯光测试关(AT2+LIGHT_TEST_OFF)
        {"AT2+ALLLIGHT_TEST_ON", at2_all_ringlight_on}, // 所有环形灯光测试开(AT2+ALLLIGHT_TEST_ON)
        {"AT2+ALLLIGHT_TEST_OFF", at2_all_ringlight_off}, // 所有环形灯光测试关(AT2+ALLLIGHT_TEST_OFF)
        {"AT2+LOGO_LIGHT_CHIPID", at2_get_logo_light_chipid}, // 获取logo灯板chipid

        // se  无参数
        {"AT2+SE_GET_VERSION", at2_se_get_version}, // 获取SE固件版本(AT2+SE_GET_VERSION)
        {"AT2+SE_GET_ACTIVE_STATUS", at2_se_get_active_status}, // 查询SE是否激活（使能）(AT2+SE_GET_ACTIVE_STATUS)
        {"AT2+SE_GET_ROOT_KEY_STATUS", at2_se_get_root_key_status}, // 获取根秘钥状态(AT2+SE_GET_ROOT_KEY_STATUS)
        {"AT2+SE_GET_ROOT_KEY", at2_se_get_root_key},// 获取根秘钥(AT2+SE_GET_ROOT_KEY)
        {"AT2+SE_GET_APP_SIG_PUB_KEY_STATUS", at2_se_get_app_sig_key_status}, // 获取SE固件签名公钥是否烧录(AT2+SE_GET_APP_SIG_PUB_KEY_STATUS)
        {"AT2+SE_SET_ACTIVE", at2_se_set_active}, // 开启（使能）防拆功能(AT2+SE_SET_ACTIVE)
        {"AT2+SE_CLEAR_TAMPER", at2_se_clear_tamper}, // 清触发(AT2+SE_CLEAR_TAMPER)
        {"AT2+SE_GET_TAMPER_STATUS", at2_se_get_tamper_status}, // 查询攻击状态(AT2+SE_GET_TAMPER_STATUS)
        {"AT2+SE_RECYCLE_KEY", at2_se_recycle_key}, // 回收SE上的秘钥(AT2+SE_RECYCLE_KEY)
        {"AT2+SE_GET_TUSN", at2_se_get_tusn}, // 读取TUSN(AT2+SE_GET_TUSN)
        {"AT2+SE_GET_TUSN_KEY", at2_se_get_tusn_key}, // 读取TUSN密钥(AT2+SE_GET_TUSN_KEY)
        {"AT2+SE_GET_TUSN_KEY_STATUS", at2_se_get_tusn_key_status}, // 读取TUSN密钥状态(AT2+SE_GET_TUSN_KEY_STATUS  A1： 未写 TUSN, A2: 已写 TUSN ,A3： 已写 TUSN 和密钥)
        {"AT2+SE_GET_RANDOM_KEY", at2_se_get_random_key}, // 获取随机秘钥(AT2+SE_GET_RANDOM_KEY)
        {"AT2+SE_RESET_GPIO", at2_se_reset_gpio}, // se 复位(AT2+SE_RESET_GPIO)
        {"AT2+SE_GET_MMI", at2_se_get_mmi}, // 获取MMI标志位(AT2+SE_GET_MMI)
        {"AT2+SE_SM4_TEST", at2_se_sm4_test}, // SM4加密测试(AT2+SE_SM4_TEST)"
        // {"AT2+SE_ROOT_KEY_GEN", at2_se_root_key_gen}, // 生成根秘钥(AT2+SE_ROOT_KEY_GEN)
        {"AT2+SE_RE_INIT", at2_se_re_init},
        {"AT2+SE_OTA_ENTER", at2_se_ota_enter}, // 进入se升级模式(AT2+SE_OTA_ENTER)
        {"AT2+SE_OTA_EXIT", at2_se_ota_exit},// 退出se升级模式(AT2+SE_OTA_EXIT)
        // se  有参数
        {"AT2+SE_SET_TUSN", at2_se_set_tusn}, // 设置TUSN(AT2+SE_SET_TUSN=00000101E550ABC)
        {"AT2+SE_SET_TUSN_KEY", at2_se_set_tusn_key}, // 写入TUSN 秘钥(AT2+SE_SET_TUSN_KEY=11313131313131313030303030303011)
        {"AT2+SE_GET_TUSN_MAC", at2_se_get_tusn_mac}, // 获取TUSN MAC值(AT2+SE_GET_TUSN_MAC=112233445566)
        {"AT2+SE_SET_TIME", at2_se_set_time}, // 设置SE生效时间(AT2+SE_SET_TIME=20240708210633)
        {"AT2+SE_DECRYPT_RANDOM_KEY", at2_se_decrypt_random_key}, // 随机秘钥解密数据(AT2+SE_DECRYPT_RANDOM_KEY=AD3399BB4BAC489DBE3E70B52050DD12)
        {"AT2+SE_DECRYPT_AND_ACTIVE", at2_se_decrypt_and_active}, // 随机密钥解密数据并使能防拆功能(AT2+SE_DECRYPT_AND_ACTIVE=AD3399BB4BAC489DBE3E70B52050DD12)
        {"AT2+SE_SET_MMI", at2_se_set_mmi}, // 设置MMI标志位(AT2+SE_SET_MMI=1)
        {"AT2+SE_SET_UART3_POWER", at2_se_set_uart3_power}, // 设置Se uart3的电源状态(AT2+SE_SET_UART3_POWER=3)
        {"AT2+SE_SET_POWER_MODE", at2_se_set_power_mode}, // 设置Se IC电源状态(AT2+SE_SET_POWER_MODE=3)
        {"AT2+SE_SET_WAKEUP_MODE", at2_se_set_wakeup_mode}, // 设置SE唤醒模式(AT2+SE_SET_WAKEUP_MODE=2)(最后一个数字无意义，兼容旧版)
        {"AT2+SE_SET_LOG_SWITCH", at2_se_set_log_switch},//开启SE LOG(AT2+SE_SET_LOG_SWITCH=0)
        {"AT2+SE_OTA_FILE_DOWNLOAD", at2_se_ota_file_download}, // SE OTA文件下载升级(AT2+SE_OTA_FILE_DOWNLOAD=1,54321)(注意接收到该指令后将占用串口10秒时间用于接受固件，除非接受完数据提前结束占用。第一个数字，默认1，表示接受完数据后马上开始升级。第二个数字，表示即将发送的固件文件真实大小。)
        // system
        {"AT2+GET_CUSTOM_SN", at2_read_custom_sn}, // 获取自定义序列号SN(AT2+GET_CUSTOM_SN)
        {"AT2+SET_CUSTOM_SN", at2_write_custom_sn}, // 设置自定义序列号SN(AT2+SET_CUSTOM_SN=MLN7HM0002493000079)
        {"AT2+FACTORY_RESET", at2_factory_reset}, // 工厂模式重置(AT2+FACTORY_RESET)
        {"AT2+POWER_OFF", at2_power_off}, // 关机(AT2+POWER_OFF)(来不及回复，直接关了)
        {"AT2+REBOOT", at2_reboot}, // 重启(AT2+REBOOT)
        {"AT2+LOG_DEBUG_ON", at2_log_on}, // 开启调试日志(AT2+LOG_DEBUG_ON)
        {"AT2+GET_FS_SIZE", at2_get_fs_size}, // 获取文件系统大小(AT2+GET_FS_SIZE)
        {"AT2+GET_HEAP_INFO", at2_get_heap_info}, // 获取当前内存使用情况(AT2+GET_HEAP_INFO)
        {"AT2+NV_WRITE", at2_nv_write}, // NV数据写入(AT2+NV_WRITE=4124,2,i,7234)
        {"AT2+NV_READ", at2_nv_read}, // NV数据读取(AT2+NV_READ=4124,2,i)
        {"AT2+CLEAR_STATION_NV", at2_clear_station_nv}, // 清除站点NV数据(AT2+CLEAR_STATION_NV)
        {"AT2+GET_APP_VER", at2_get_app_version},   // 获取底包版本(AT2+GET_APP_VER)
        {"AT2+GET_HW_VERSION", at2_get_hw_version}, // 获取硬件版本(AT2+GET_HW_VERSION)
        {"AT2+GET_SUPPLIER_CHECK", at2_get_battery_supplier_check}, // 获取电池供应商检查(AT2+GET_SUPPLIER_CHECK)
        {"AT2+GET_SW_VERSION", at2_get_sw_version}, // 获取系统版本(AT2+GET_SW_VERSION)
        {"AT2+REBOOT_TO_DOWNLOAD", at2_reboot_to_download}, // 重启进入下载模式(AT2+REBOOT_TO_DOWNLOAD)
        {"AT2+ENABLE_MODULE", at2_enable_module}, // 使能模块(AT2+ENABLE_MODULE=ALL,1)(最后一个数字,1表示使能，0表示去使能)
        {"AT2+GET_BOOT_CAUSE", at2_get_boot_cause}, // 获取启动原因(AT2+GET_BOOT_CAUSE)
        {"AT2+ENABLE_IDLE_POWEROFF", at2_enable_idle_poweroff}, // 使能空闲关机(AT2+ENABLE_IDLE_POWEROFF)
        {"AT2+ENTER_KEY_TEST", at2_enter_key_test}, // 进入按键测试模式(AT2+ENTER_KEY_TEST)
        {"AT2+GET_BARCODE", at2_get_barcode}, // 获取barcode(AT2+GET_BARCODE)
        {"AT2+DELETE_DIR", at2_delete_dir}, // 删除目录(AT2+DELETE_DIR=/aging_test)
        {"AT2+DELETE_FILE", at2_delete_file}, // 删除文件(AT2+DELETE_FILE=/aging_test/aging_test_config.json)
        {"AT2+READ_FILE", at2_read_file}, // 读取文件(AT2+READ_FILE=/aging_test/aging_test_config.json)
        {"AT2+ENABLE_CHARGE", at2_enable_charge}, // 使能充电(AT2+ENABLE_CHARGE=1)(1表示使能，0表示去使能)
        {"AT2+SET_CHARGE_LIMIT", at2_set_charge_limit}, // 设置充电限额(AT2+SET_CHARGE_LIMIT=00010)
        {"AT2+GET_ICCID", at2_get_iccid}, // 获取SIM卡ICCID(AT2+GET_ICCID)
        {"AT2+GET_IMEI", at2_get_imei},   // 获取IMEI(AT2+GET_IMEI)
        {"AT2+IS_SYSTEM_READY", at2_is_system_ready},   // 获取系统是否启动完毕(AT2+IS_SYSTEM_READY)
        {"AT2+GET_HW_INFO", at2_get_hw_info},  // 获取系统硬件版本号(V1.1.1.1)
        {"AT2+IS_SUPPORT_LOGOLIGHT", at2_is_support_logolight},  // 获取系统是否支持logo灯
        {"AT2+IS_SUPPORT_MCU", at2_is_support_mcu},  // 获取系统是否支持mcu
        {"AT2+HOME_PAGE", at2_go_home_page},  // 返回UI页面首页
        {"AT2+SHOW_PCBA_MMI_PAGE", at2_show_pcba_mmi_item},  // 展示pcba_mmi测试项
        {"AT2+GET_SECUREQUERY", at2_get_securequery},  // 获取设备熔丝状态
        //mcu
        {"AT2+MCU_OTA_ENTER", at2_mcu_ota_enter},//
        {"AT2+MCU_VERSION", at2_mcu_version},//
        {"AT2+MCU_ADC", at2_mcu_adc},//
        {"AT2+MCU_CHIPID", at2_mcu_chipid},//
        {"AT2+MCU_RESET", at2_mcu_reset},
        {"AT2+MCU_ADC_ENABLE", at2_mcu_adc_enable},

        // nfc
        {"AT2+NFC_SET_TEST_TAG", at2_nfc_write_test_tag}, // 写入测试标签(AT2+NFC_SET_TEST_TAG)
        {"AT2+NFC_READER_ON", at2_nfc_reader_on}, // NFC读卡器开关(AT2+NFC_READER_ON=1)(1表示开，0表示关)
        {"AT2+NFC_UID",  at2_nfc_uid}, // 获取本设备TAG或非本设备NFC UID(AT2+NFC_UID=0|1)（0表示本设备TAG UID，1表示非本设备NFC UID）
        {"AT2+NFC_IS_TAG_MODE",  at2_nfc_is_tag_mode}, // 查询tag是否为标签模式
        {"AT2+NFC_RECOVERY_TAG_MODE",  at2_nfc_recovery_tag_mode}, // 恢复tag是为标签模式
        {"AT2+NFC_SET_DUMP_DATA_FLAG",  at2_nfc_set_dump_all_data_flag}, // 设置标签初始化时（fm19510_init）是否打印所有标签数据的开关，AT2+NFC_SET_DUMP_DATA_FLA=1|0，(1表示开，0表示关)
        {"AT2+NFC_IS_CHANNEL_MODE",  at2_nfc_is_channel_mode}, // 查询tag是否为通道模式
        {"AT2+NFC_SET_CHANNEL_MODE",  at2_nfc_set_channel_mode}, // 设置tag是为通道模式

        // lcd
        {"AT2+SET_BRIGHTNESS", at2_set_lcd_brightness}, // 设置LCD亮度(AT2+SET_BRIGHTNESS=100)(0-100)
        {"AT2+SET_BGCOLOR", at2_set_lcd_bg_color}, // 设置LCD背景色(AT2+SET_BGCOLOR=WHITE)
        {"AT2+LCD_ENABLE", at2_set_lcd_enable}, // 使能LCD(AT2+LCD_ENABLE=1)(1表示使能，0表示去使能)
        {"AT2+DIGITALLCD", at2_set_segment_code_lcd_str}, // 设置段码屏文本(AT2+DIGITALLCD=123)
        {"AT2+DIGITALLCD_BACKLIGHT_SWITCH", at2_segment_code_lcd_backlight_switch}, // 控制段码屏背光开关(AT2+DIGITALLCD_BACKLIGHT_SWITCH=1)(1表示开，0表示关)
        {"AT2+DIGITALLCD_BRIGHTNESS", at2_set_segment_code_lcd_brightness},
        // scan
        {"AT2+SCAN_LIGHT_ON", at2_scan_light_on}, // 开启扫描灯开(AT2+SCAN_LIGHT_ON)
        {"AT2+SCAN_LIGHT_OFF", at2_scan_light_off}, // 关闭扫描灯开(AT2+SCAN_LIGHT_OFF)
        {"AT2+SCANCODE", at2_scancode}, // 扫码(AT2+SCANCODE)
        {"AT2+SCAN_USB_PREVIEW", at2_scan_usb_preview}, // 扫码头USB port5预览
        {"AT2+SCAN_BRIGHTNESS", at2_scan_brightness},
        // aging
        {"AT2+AGING_ON", at2_aging_start_or_close}, // 开启老化测试(AT2+AGING_ON=1)(1表示开启，0表示关闭)
        {"AT2+AGING_ON?", at2_aging_get_status}, // 获取老化测试状态(AT2+AGING_ON?)
        {"AT2+AGING_SET_CONFIG", at2_aging_set_config}, // 设置老化测试配置(AT2+AGING_SET_CONFIG=reboot-60-1,sound-120-1,led-300-1,tof-120-1,nfc-180-1,lcd-120-1,scanner-120-1,wifi-120-1,se-120-1)(模块-分钟-开关，1表示开，0表示关)
        {"AT2+AGING_GET_CONFIG", at2_aging_get_config}, // 读取老化测试配置(AT2+AGING_GET_CONFIG)
        {"AT2+AGING_SHOW_UI", at2_aging_show_ui}, // 设置老化测试项是否显示(AT2+AGING_SHOW_UI=reboot-1,sound-1,led-1,tof-1,nfc-1,lcd-1,scanner-1,wifi-1,se-1,i2c-0,sleep-0)(1表示显示，0表示不显示)
        // flash
        {"AT2+FLASH_PRESS_TEST_ON", at2_flash_press_test_start_or_close}, // 开启FLASH测试(AT2+FLASH_PRESS_TEST_ON=1)(1表示开启，0表示关闭)
        {"AT2+FLASH_PRESS_TEST_ON?", at2_flash_press_test_get_status}, // 获取FLASH测试状态(AT2+FLASH_PRESS_TEST_ON?)
        {"AT2+GET_EXT_FLASH_INFO", at2_get_ext_flash_info},     // 获取外部flash信息(AT2+GET_EXT_FLASH_INFO)
        {"AT2+GET_INNER_FLASH_INFO", at2_get_inner_flash_info}, // 获取内部flash信息(AT2+GET_INNER_FLASH_INFO)
        // wifi ota
        {"AT2+WIFI_OTA_ENTER", at2_wifi_ota_enter}, // 进入wifi升级模式(AT2+WIFI_OTA_ENTER)
        {"AT2+WIFI_OTA_EXIT", at2_wifi_ota_exit},// 退出wifi升级模式(AT2+WIFI_OTA_EXIT)
        {"AT2+WIFI_SLEEP", at2_wifi_sleep},// 控制WiFi模块的休眠与唤醒(AT2+WIFI_SLEEP=1)
        {"AT2+WIFI_MCU_SLEEP", at2_wifi_mcu_sleep},// 控制Cat1、WIFI模块的休眠(AT2+WIFI_MCU_SLEEP)
        {"AT2+WIFI_ENABLE", at2_wifi_enable},// 控制WiFi上下电(AT2+WIFI_ENABLE=1)
        {"AT2+WIFI_SET_OTA_BAUD", at2_wifi_set_ota_baud},// 设置WiFi升级模式波特率(AT2+WIFI_SET_OTA_BAUD=115200)(下载射频固件时，波特率需要设置为115200。下载完成后，设置回默认1000000。断电不保存。)

        //test_cases
        /*
        单项AT2+TEST_CASES_START=WIFI
        单项AT2+TEST_CASES_START=WIFI(0|test)
        多项AT2+TEST_CASES_START=WIFI,SOCKEY
        AT2+TEST_CASES_START=ALL
        AT2+TEST_CASES_START=SOCKET(网络类型|测试类型|服务器端口|服务器IP)
        AT2+TEST_CASES_START=SOCKET(2|0|12990|119.23.17.69) // 测试wifi吞吐量

        */
        {"AT2+TEST_CASES_START", at2_test_cases_start}, // 开始测试用例
        {"AT2+TEST_BLE_START_ROLE", at2_test_ble_service_start},// 单测指令AT2+TEST_BLE_START_ROLE=1 测试常规BLE接口；【配对测试--AT2+TEST_BLE_START_ROLE=10,10 客户端  AT2+TEST_BLE_START_ROLE=20,10 服务端】 两台设备单测接口后，然后连接互测 默认测试100轮,带次数10的话，就是测10次，0的话次数就默认测试100轮，每轮接近1分钟，必须搭配才能测试
         //单测指令AT2+TEST_BLE_START_ROLE=8 一直压测扫描
        
};

/**
 * 解析AT2命令，如AT2命令格式如下："AT2+AUDIO_WRITE=04:05,06:07";将=号前后拆分开
 */
static CMD *cmd_parser(char *cmd_str)
{
    const char *delim = "=";

    if (cmd_str == NULL)
    {
        orb_log_ext_e("cmd_str=NULL");
        return NULL;
    }

    fibo_textTrace("cmd_str=%s,len=%d", cmd_str, strlen(cmd_str));

    CMD *cmd = fibo_malloc(sizeof(CMD));

    if (cmd != NULL)
    {
        memset(cmd, 0, sizeof(CMD));
        cmd->cmd = strtok(cmd_str, delim);
        cmd->params = strtok(NULL, delim);
    }

    return cmd;
}

/**
 * 解析寄存器参数，如04:05，将:号前后拆分开，并保存在reg,value中
 */
int reg_params_parser(REG_PARAM *regs)
{
    const char *delim = ":";
    if (regs != NULL)
    {
        char parse_token[PARAMS_BUFFER_SIZE] = {0};
        memcpy(parse_token, regs->params, strlen(regs->params)); // strtok破坏数据，特使用临时数据解析
        regs->reg = atoi(strtok(parse_token, delim));
        regs->value = atoi(strtok(NULL, delim));

        return GAPP_RET_OK;
    }

    return GAPP_RET_PARAMS_ERROR;
}

/**
 * 解析AT命令参数部分（等号后面），如"5,6,7,8" 以,切割成4个不同字符串；
 * @params 为AT命令原始参数数据；
 * @out 为用于存放切割出来的字符串缓冲区；
 * @out_size 为out缓冲区大小；
 * return 返回切割出了多少个字符串；
 */
int at2_params_parser(char *params, char *out[], int out_size)
{
    const char *delim = ",";
    size_t idx = 0;
    char *token = strtok(params, delim);

    if (token == NULL)
    {
        return 0;
    }

    out[idx] = token;

    idx = 1;

    while ((token = strtok(NULL, delim)) != NULL && idx < out_size)
    {
        out[idx] = token;
        idx++;
    }

    return idx;
}
/**
 * 解析AT2指令
 * @cmd_str 为完整AT2指令，如"AT2+AUDIO_WRITE=04:05,06:07"
 */
int at2_cmd_parser(atDevice_t *th, char *cmd_str, char *out)
{
    int res = GAPP_RET_OPTION_NOT_SUPPORT;
    char *splite_params[MAX_PARAMS_SIZE] = {NULL};
    int valid_params_size = 0;

    /**
     * 消息预处理
     */
    for (int i = 0; i < sizeof(pre_transform_tables) / sizeof(msg_pretransform); i++)
    {
        if (strncmp(cmd_str, pre_transform_tables[i].header, strlen(pre_transform_tables[i].header)) == 0)
        {
            if (pre_transform_tables[i].pretransform != NULL)
            {
                res = pre_transform_tables[i].pretransform(th, cmd_str);

                if (res == GAPP_RET_NOT_NEED_PROCESS)
                {
                    return GAPP_RET_NOT_NEED_PROCESS;
                }

                break;
            }
        }
    }

    CMD *cmd = cmd_parser(cmd_str);
    orb_log_ext_i("cmd->cmd=%s,cmd->params=%s", cmd->cmd, cmd->params);

    if (cmd != NULL && cmd->cmd != NULL)
    {
        bool supported = false;
        for (int i = 0; i < sizeof(tables) / sizeof(msg_table); i++)
        {
            if (strcmp(cmd->cmd, tables[i].cmd) == 0)
            {
                supported = true;
                if (tables[i].perform != NULL)
                {
                    valid_params_size = at2_params_parser(cmd->params, splite_params, MAX_PARAMS_SIZE);
                    cmd->splite_size = valid_params_size;
                    cmd->splite_params = splite_params;

                    res = tables[i].perform(cmd, out);
                    break;
                }
            }
        }

        if (!supported)
        {
            res = GAPP_RET_OPTION_NOT_SUPPORT;
        }

        fibo_free(cmd);
    }

    return res;
}



void cmd_parser_init(atDevice_t **th)
{
    orb_init_wifi_at(th);
}

static int at_pretransform(atDevice_t *th, char *msg)
{
    orb_wifi_send((uint8_t *)msg, strlen(msg));

    return GAPP_RET_NOT_NEED_PROCESS; // 指令已经发送返回值
}

static int at2_pretransform(atDevice_t *th, char *msg)
{
    int cmd_str_len = strlen(msg);
    if ((cmd_str_len > 6) && (msg[cmd_str_len - 2] == '\r') && (msg[cmd_str_len - 1] == '\n'))
    {
        msg[cmd_str_len - 2] = '\0';
    }

    return GAPP_RET_OK;
}

