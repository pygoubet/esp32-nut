#include "network/smtp_notifier.h"
#include <EMailSender.h>
#include "core/app_logger.h"

struct SmtpPayload { NotificationsSettings s; String subject, body; };

void SmtpNotifier::sendAsync(const NotificationsSettings& s, const String& subject, const String& body) {
    if (s.smtp_server.isEmpty() || s.smtp_email_from.isEmpty() || s.smtp_email_to.isEmpty()) {
        AppLogger::log("WARN", "[SMTP] Notification '%s' skipped: server, sender, or recipient is missing",
                       subject.c_str());
        return;
    }
    // EMailSender 4.x uses port 465 for implicit TLS and port 587 for STARTTLS. It does not
    // support an unencrypted SMTP session on ESP32.
    if (!s.smtp_tls || (s.smtp_port != 465 && s.smtp_port != 587)) {
        AppLogger::log("WARN", "[SMTP] Notification '%s' skipped: EMailSender requires TLS on port 465 or 587",
                       subject.c_str());
        return;
    }

    auto* p = new SmtpPayload{s, subject, body};
    if (xTaskCreate([](void* arg) {
        auto* q = static_cast<SmtpPayload*>(arg);
        bool sent = false;
        String result_code;
        String result_desc;
        {
            // FreeRTOS self-deletion does not unwind C++ stack objects. Destroy the sender
            // before deleting this task so its network client is cleaned up first.
            EMailSender sender(q->s.smtp_username.c_str(), q->s.smtp_password.c_str(),
                               q->s.smtp_email_from.c_str(), "ESP32-NUT",
                               q->s.smtp_server.c_str(), q->s.smtp_port);
            sender.setEHLOCommand(true);
            sender.setUseAuth(!q->s.smtp_username.isEmpty() && !q->s.smtp_password.isEmpty());

            EMailSender::EMailMessage message;
            message.mime = MIME_TEXT_PLAIN;
            message.subject = q->subject;
            message.message = q->body;
            const EMailSender::Response response = sender.send(q->s.smtp_email_to, message);
            sent = response.status;
            result_code = response.code;
            result_desc = response.desc;
        }
        if (sent) {
            AppLogger::log("INFO", "[SMTP] Notification sent: '%s' to %s", q->subject.c_str(),
                           q->s.smtp_email_to.c_str());
        } else {
            AppLogger::log("WARN", "[SMTP] Notification '%s' failed (code %s): %s", q->subject.c_str(),
                           result_code.c_str(), result_desc.length() > 0 ? result_desc.c_str() : "no details");
        }
        delete q;
        vTaskDelete(nullptr);
    }, "smtp_send", 8192, p, 1, nullptr) != pdPASS) {
        AppLogger::log("ERROR", "[SMTP] Could not queue notification '%s': task creation failed", subject.c_str());
        delete p;
    }
}
