#!/bin/bash
# Порог срабатывания в %
LIMIT=10
# Получаем данные о батарее
BATTERY=$(ls /sys/class/power_supply/ | grep '^BAT')
if [ -z "$BATTERY" ]; then
    exit 0
fi
CAPACITY=$(cat /sys/class/power_supply/$BATTERY/capacity)
STATUS=$(cat /sys/class/power_supply/$BATTERY/status)

# Проверяем, разряжается ли батарея и не ниже ли порога
if [ "$STATUS" == "Discharging" ] && [ "$CAPACITY" -le "$LIMIT" ]; then
    notify-send -u critical -i battery-caution "Низкий заряд батареи" "Осталось ${CAPACITY}%. Подключите зарядное устройство."
fi
