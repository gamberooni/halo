from __future__ import annotations

from halo.domain.chat.models import Platform
from halo.domain.customers.dao import CustomerDAO
from halo.domain.customers.models import Customer
from halo.domain.customers.service import CustomerService


class TestPreferredChannelAutoDetect:
    async def test_sets_channel_on_first_call(self, customer_svc: CustomerService):
        customer = await customer_svc.create(name="Alice", email="alice@example.com")
        assert customer.preferred_channel is None
        assert customer.preferred_channel_manual is False

        await customer_svc.set_preferred_channel_if_unset(customer.id, Platform.WHATSAPP)

        updated = await customer_svc.get(customer.id)
        assert updated.preferred_channel == Platform.WHATSAPP
        assert updated.preferred_channel_manual is False

    async def test_no_op_when_manual_is_true(self, customer_svc: CustomerService):
        customer = await customer_svc.create(name="Bob", email="bob@example.com")
        await customer_svc.update(customer.id, preferred_channel=Platform.WHATSAPP)

        await customer_svc.set_preferred_channel_if_unset(customer.id, Platform.MESSENGER)

        updated = await customer_svc.get(customer.id)
        assert updated.preferred_channel == Platform.WHATSAPP
        assert updated.preferred_channel_manual is True

    async def test_no_op_when_channel_already_matches(self, customer_svc: CustomerService):
        customer = await customer_svc.create(name="Carol", email="carol@example.com")
        await customer_svc.set_preferred_channel_if_unset(customer.id, Platform.WHATSAPP)

        await customer_svc.set_preferred_channel_if_unset(customer.id, Platform.WHATSAPP)

        updated = await customer_svc.get(customer.id)
        assert updated.preferred_channel == Platform.WHATSAPP
        assert updated.preferred_channel_manual is False

    async def test_nonexistent_customer_no_error(self, customer_svc: CustomerService):
        result = await customer_svc.set_preferred_channel_if_unset(
            "nonexistent-id", Platform.WHATSAPP
        )
        assert result is None


class TestPreferredChannelManualOverride:
    async def test_update_sets_manual_flag(self, customer_svc: CustomerService):
        customer = await customer_svc.create(name="Dave", email="dave@example.com")
        await customer_svc.update(customer.id, preferred_channel=Platform.INSTAGRAM)

        updated = await customer_svc.get(customer.id)
        assert updated.preferred_channel == Platform.INSTAGRAM
        assert updated.preferred_channel_manual is True

    async def test_clear_preferred_channel_resets_both(self, customer_svc: CustomerService):
        customer = await customer_svc.create(name="Eve", email="eve@example.com")
        await customer_svc.update(customer.id, preferred_channel=Platform.WHATSAPP)

        await customer_svc.update(customer.id, clear_preferred_channel=True)

        updated = await customer_svc.get(customer.id)
        assert updated.preferred_channel is None
        assert updated.preferred_channel_manual is False

    async def test_clear_then_auto_detect_works_again(self, customer_svc: CustomerService):
        customer = await customer_svc.create(name="Frank", email="frank@example.com")
        await customer_svc.update(customer.id, preferred_channel=Platform.WHATSAPP)
        await customer_svc.update(customer.id, clear_preferred_channel=True)

        await customer_svc.set_preferred_channel_if_unset(customer.id, Platform.INSTAGRAM)

        updated = await customer_svc.get(customer.id)
        assert updated.preferred_channel == Platform.INSTAGRAM
        assert updated.preferred_channel_manual is False

    async def test_update_without_preferred_channel_does_not_change_it(
        self, customer_svc: CustomerService
    ):
        customer = await customer_svc.create(name="Grace", email="grace@example.com")
        await customer_svc.update(customer.id, preferred_channel=Platform.WHATSAPP)

        await customer_svc.update(customer.id, name="Grace Updated")

        updated = await customer_svc.get(customer.id)
        assert updated.name == "Grace Updated"
        assert updated.preferred_channel == Platform.WHATSAPP
        assert updated.preferred_channel_manual is True


class TestPreferredChannelPersistence:
    async def test_dao_persists_and_reads_preferred_channel(self, customer_dao: CustomerDAO):
        c = Customer.new("Helen", "helen@example.com", preferred_channel=Platform.INSTAGRAM)
        await customer_dao.create(c)

        result = await customer_dao.get_by_id(c.id)
        assert result is not None
        assert result.preferred_channel == Platform.INSTAGRAM
        assert result.preferred_channel_manual is False

    async def test_default_values_on_new_customer(
        self,
    ):
        c = Customer.new("Ivy", "ivy@example.com")
        assert c.preferred_channel is None
        assert c.preferred_channel_manual is False

    async def test_dao_update_persists_channel_change(self, customer_dao: CustomerDAO):
        c = Customer.new("Jack", "jack@example.com")
        await customer_dao.create(c)

        c.preferred_channel = Platform.WHATSAPP
        c.preferred_channel_manual = True
        await customer_dao.update(c)

        result = await customer_dao.get_by_id(c.id)
        assert result is not None
        assert result.preferred_channel == Platform.WHATSAPP
        assert result.preferred_channel_manual is True
