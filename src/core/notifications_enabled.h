#ifndef CORE_NOTIFICATIONS_ENABLED_H
#define CORE_NOTIFICATIONS_ENABLED_H

// PSRAM-capable PlatformIO profiles define ENABLE_PSRAM. No-PSRAM builds omit notification
// configuration, scheduling, SMTP transport and the matching Web UI/API implementation.
#if defined(ENABLE_PSRAM)
#define NUT_NOTIFICATIONS_ENABLED
#endif

#endif // CORE_NOTIFICATIONS_ENABLED_H
