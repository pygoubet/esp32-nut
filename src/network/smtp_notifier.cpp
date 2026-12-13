#include "core/notifications_enabled.h"
#ifdef NUT_NOTIFICATIONS_ENABLED
#include <NetworkClient.h>
#include <ESP_SSLClient.h>
#include <mutex>
#include "network/smtp_notifier.h"
#define ENABLE_SMTP
#define READYMAIL_NO_GLOBAL_INSTANCE
#include <ReadyMail.h>
#include "core/app_logger.h"

struct SmtpPayload { NotificationsSettings s; String subject, body; };

namespace {

// The network manager activates Wi-Fi or Ethernet before notifications are sent. NetworkClient
// uses that active route; ESP_SSLClient provides configurable TLS buffers for ReadyMail.
NetworkClient smtp_network_client;
ESP_SSLClient* active_smtp_ssl_client = nullptr;
std::mutex smtp_mutex;

void startSmtpTls(bool& success) {
    success = active_smtp_ssl_client && active_smtp_ssl_client->connectSSL();
}

bool sendSmtp(const SmtpPayload& payload, String& resultCode, String& resultDescription) {
    std::lock_guard<std::mutex> lock(smtp_mutex);
    ESP_SSLClient tlsClient;
    tlsClient.setClient(&smtp_network_client);
    tlsClient.setInsecure(); // Certificate validation needs a configurable CA setting.
    tlsClient.setBufferSizes(2048, 1024); // RX = 2KB, TX = 1KB.

    const bool implicitTls = payload.s.smtp_tls && payload.s.smtp_port == 465;
    const bool startTls = payload.s.smtp_tls && payload.s.smtp_port == 587;
    tlsClient.enableSSL(implicitTls);
    active_smtp_ssl_client = &tlsClient;

    SMTPClient smtp(tlsClient, startTls ? startSmtpTls : nullptr, startTls);
    SMTPResponseCallback responseCallback = [](SMTPStatus status) {
        if (status.text.length() > 0 && (status.errorCode != 0 || status.statusCode >= 400)) {
            AppLogger::log("WARN", "[SMTP] Error %d, server response %d: %s", status.errorCode,
                           status.statusCode, status.text.c_str());
        }
    };

    const bool secure = payload.s.smtp_tls;
    bool ready = smtp.connect(payload.s.smtp_server, payload.s.smtp_port, responseCallback, secure);
    const bool hasCredentials = !payload.s.smtp_username.isEmpty() &&
                                !payload.s.smtp_password.isEmpty();
    const char* failureStage = "connect";
    if (ready && smtp.isConnected() && hasCredentials) {
        failureStage = "authentication";
        ready = smtp.authenticate(payload.s.smtp_username, payload.s.smtp_password,
                                 readymail_auth_password);
    }

    bool sent = false;
    if (ready && smtp.isConnected()) {
        failureStage = "send";
        SMTPMessage message;
        message.headers.add(rfc822_from, "ESP32-NUT <" + payload.s.smtp_email_from + ">");
        message.headers.add(rfc822_to, payload.s.smtp_email_to);
        message.headers.add(rfc822_subject, payload.subject);
        message.text.body(payload.body);
        message.timestamp = (uint32_t)time(nullptr);
        sent = smtp.send(message);
    } else if (ready) {
        failureStage = "authentication";
    }

    const SMTPStatus status = smtp.status();
    resultCode = String(status.statusCode);
    resultDescription = status.text;
    if (!sent && resultDescription.length() == 0) {
        resultDescription = "ReadyMail error " + String(status.errorCode) + " during " + failureStage;
    }
    smtp.stop();
    active_smtp_ssl_client = nullptr;
    return sent;
}

void sendQueuedSmtp(SmtpPayload* queued) {
    String resultCode, resultDescription;
    const bool sent = sendSmtp(*queued, resultCode, resultDescription);
    if (sent) {
        AppLogger::log("INFO", "[SMTP] Notification sent: '%s' to %s", queued->subject.c_str(),
                       queued->s.smtp_email_to.c_str());
    } else {
        AppLogger::log("WARN", "[SMTP] Notification '%s' failed (code %s): %s",
                       queued->subject.c_str(), resultCode.c_str(),
                       resultDescription.length() > 0 ? resultDescription.c_str() : "no details");
    }
    delete queued;
}

} // namespace

void SmtpNotifier::sendAsync(const NotificationsSettings& settings, const String& subject, const String& body) {
    if (settings.smtp_server.isEmpty() || settings.smtp_email_from.isEmpty() || settings.smtp_email_to.isEmpty()) {
        AppLogger::log("WARN", "[SMTP] Notification '%s' skipped: server, sender, or recipient is missing",
                       subject.c_str());
        return;
    }

    const bool supportedTls = settings.smtp_tls && (settings.smtp_port == 465 || settings.smtp_port == 587);
    const bool supportedPlain = !settings.smtp_tls && settings.smtp_port == 25;
    if (!supportedTls && !supportedPlain) {
        AppLogger::log("WARN", "[SMTP] Notification '%s' skipped: TLS requires port 465/587; plain SMTP requires port 25",
                       subject.c_str());
        return;
    }

    auto* payload = new SmtpPayload{settings, subject, body};
    if (xTaskCreate([](void* arg) {
        auto* queued = static_cast<SmtpPayload*>(arg);
        sendQueuedSmtp(queued);
        vTaskDelete(nullptr);
    }, "smtp_send", 8192, payload, 1, nullptr) != pdPASS) {
        AppLogger::log("ERROR", "[SMTP] Could not queue notification '%s': task creation failed",
                       subject.c_str());
        delete payload;
    }
}
#endif // NUT_NOTIFICATIONS_ENABLED
