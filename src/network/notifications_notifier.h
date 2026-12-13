#ifndef NETWORK_NOTIFICATIONS_NOTIFIER_H
#define NETWORK_NOTIFICATIONS_NOTIFIER_H

#include "core/notifications_enabled.h"
#ifdef NUT_NOTIFICATIONS_ENABLED
#include <Arduino.h>
#include "core/notifications_settings_store.h"

class NotificationsnNotifier {
public:
    static void sendAsync(const NotificationsSettings& settings, const String& subject, const String& body);
};
#endif // NUT_NOTIFICATIONS_ENABLED

#endif // NETWORK_NOTIFICATIONS_NOTIFIER_H