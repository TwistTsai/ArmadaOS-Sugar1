// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/i2c.h>
#include <linux/of.h>

static struct i2c_client *touch;

static int __init sugar1_init(void)
{
    struct i2c_board_info info = { I2C_BOARD_INFO("cst3640", 0x1a) };
    struct i2c_adapter *bus;
    struct device_node *node;
    int ret = -ENODEV;
    u32 addr;

    bus = i2c_get_adapter(3);
    if (!bus)
        return -ENODEV;
    node = of_get_child_by_name(bus->dev.of_node, "hynitron");
    if (node && of_device_is_compatible(node, "hyn,3640") &&
        !of_property_read_u32(node, "reg", &addr) && addr == 0x1a &&
        !of_device_is_available(node)) {
        info.fwnode = of_fwnode_handle(node);
        touch = i2c_new_client_device(bus, &info);
        ret = PTR_ERR_OR_ZERO(touch);
    }
    of_node_put(node);
    i2c_put_adapter(bus);
    return ret;
}
static void __exit sugar1_exit(void)
{
    i2c_unregister_device(touch);
}
module_init(sugar1_init);
module_exit(sugar1_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Sugar 1 optional DSI-1 CST3640 client for R5b");
