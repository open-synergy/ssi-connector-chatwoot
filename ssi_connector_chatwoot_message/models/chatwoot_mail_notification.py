# Copyright 2026 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)

from odoo import api, fields, models


class ChatwootMailNotification(models.Model):
    """Binding between a chatter notification and a Chatwoot message.

    One binding stands for one message sent to one recipient. Odoo only
    creates it; the export to Chatwoot runs in a queue job.
    """

    _name = "chatwoot.mail.notification"
    _inherit = "external.binding"
    _description = "Chatwoot Message Binding"
    _order = "id desc"

    name = fields.Char(
        string="Name",
        compute="_compute_name",
        compute_sudo=True,
        store=True,
        help="Inbox, recipient and message date of this binding",
    )
    odoo_id = fields.Many2one(
        comodel_name="mail.notification",
        string="Notification",
        required=True,
        ondelete="cascade",
        help="Chatter notification sent through Chatwoot",
    )
    inbox_id = fields.Many2one(
        comodel_name="chatwoot.inbox",
        string="Inbox",
        required=True,
        ondelete="restrict",
        help="Chatwoot inbox the message is sent through",
    )
    conversation_id = fields.Many2one(
        comodel_name="chatwoot.conversation",
        string="Conversation",
        ondelete="set null",
        help="Chatwoot conversation the message was posted in",
    )
    backend_id = fields.Many2one(
        comodel_name="chatwoot.backend",
        string="Chatwoot Backend",
        related="inbox_id.backend_id",
        store=True,
        help="Chatwoot backend of the inbox",
    )
    chatwoot_id = fields.Char(
        string="Chatwoot Message ID",
        help="Identifier of the message in Chatwoot",
    )
    sync_date = fields.Datetime(
        string="Last Synchronization",
        help="Date of the last export of this message",
    )

    @api.depends(
        "inbox_id.name",
        "odoo_id.res_partner_id.name",
        "odoo_id.mail_message_id.date",
    )
    def _compute_name(self):
        """Compute the name as ``<inbox> / <recipient> / <date>``.

        The date is the one of the notified message. Empty parts are left
        out.
        """
        for record in self:
            notification = record.odoo_id
            parts = (
                record.inbox_id.name,
                notification.res_partner_id.name,
                fields.Datetime.to_string(notification.mail_message_id.date),
            )
            result = " / ".join(part for part in parts if part)
            record.name = result

    def export_record(self):
        """Export this message to Chatwoot.

        Designed to be called via ``with_delay()``. The job runs as
        superuser because the user who posted the message may not be
        allowed to write bindings.

        :return: the result message of the exporter
        """
        self.ensure_one()
        binding = self.sudo()
        with binding.backend_id.work_on(self._name) as work:
            exporter = work.component(usage="exporter")
            return exporter.run(binding)
