# Copyright 2026 PT. Simetri Sinergi Indonesia
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo_yaml_test import YamlTransactionCase

from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestChatwootBindingNames(YamlTransactionCase):
    """Tests of the display names of conversation and message bindings."""

    def setUp(self):
        """Create the contact inbox and message fixtures of the search."""
        super().setUp()
        backend = self.env["chatwoot.backend"].create(
            {
                "name": "Python Binding Name Backend",
                "url": "https://chatwoot.example.com",
                "account_id": 1,
                "api_token": "test-token",
            }
        )
        self.inbox = self.env["chatwoot.inbox"].create(
            {
                "name": "Python Searchable Inbox",
                "backend_id": backend.id,
                "chatwoot_id": "15",
                "allow_outgoing": True,
            }
        )
        self.partner = self.env["res.partner"].create(
            {"name": "Python Searchable Recipient"}
        )
        partner_binding = (
            self.env["chatwoot.res.partner"]
            .with_context(connector_no_export=True)
            .create({"odoo_id": self.partner.id, "backend_id": backend.id})
        )
        self.contact_inbox = self.env["chatwoot.contact.inbox"].create(
            {"partner_binding_id": partner_binding.id, "inbox_id": self.inbox.id}
        )

    def test_binding_name_scenarios(self):
        """Run the YAML scenarios of the binding display names."""
        self.run_yaml_scenario("test_data_chatwoot_binding_names.yaml")

    def test_conversation_name_search(self):
        """Assert a conversation is named and found by its partner name.

        Pure Python - trigger P1 (L-01: the ``call`` action discards the
        return value of ``name_get`` and ``name_search``).
        """
        conversation = self.env["chatwoot.conversation"].create(
            {"contact_inbox_id": self.contact_inbox.id}
        )
        self.assertEqual(
            conversation.name_get(),
            [(conversation.id, self.contact_inbox.display_name)],
        )
        result = self.env["chatwoot.conversation"].name_search(
            "Python Searchable Recipient"
        )
        self.assertEqual([item[0] for item in result], conversation.ids)

    def test_message_binding_name_search(self):
        """Assert a message binding is found by its inbox name.

        Pure Python - trigger P1 (L-01: the ``call`` action discards the
        return value of ``name_get`` and ``name_search``).
        """
        message = self.env["mail.message"].create(
            {"message_type": "comment", "date": "2026-01-02 03:04:05"}
        )
        notification = self.env["mail.notification"].create(
            {
                "mail_message_id": message.id,
                "res_partner_id": self.partner.id,
                "notification_type": "chatwoot",
            }
        )
        binding = (
            self.env["chatwoot.mail.notification"]
            .with_context(connector_no_export=True)
            .create({"odoo_id": notification.id, "inbox_id": self.inbox.id})
        )
        self.assertEqual(
            binding.name_get(),
            [
                (
                    binding.id,
                    "Python Searchable Inbox / Python Searchable Recipient / "
                    "2026-01-02 03:04:05",
                )
            ],
        )
        result = self.env["chatwoot.mail.notification"].name_search(
            "Python Searchable Inbox"
        )
        self.assertEqual([item[0] for item in result], binding.ids)
