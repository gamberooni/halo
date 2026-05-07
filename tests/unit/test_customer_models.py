from __future__ import annotations

from halo.domain.customers.models import Customer, CustomerLink


class TestCustomerModel:
    def test_new_customer_defaults(self):
        customer = Customer.new("Bob", "bob@example.com")
        assert customer.name == "Bob"
        assert customer.email == "bob@example.com"
        assert customer.phone is None
        assert customer.notes is None
        assert customer.is_active is True
        assert customer.preferred_channel is None
        assert customer.preferred_channel_manual is False
        assert customer.whatsapp_id is None
        assert customer.messenger_id is None
        assert customer.instagram_id is None
        assert customer.id != ""

    def test_new_customer_with_platform_ids(self):
        customer = Customer.new(
            "Maria",
            "maria@example.com",
            whatsapp_id="551199999999",
            messenger_id="123456789",
            instagram_id="insta_maria",
        )
        assert customer.whatsapp_id == "551199999999"
        assert customer.messenger_id == "123456789"
        assert customer.instagram_id == "insta_maria"

    def test_new_customer_with_partial_platform_ids(self):
        customer = Customer.new("John", "john@example.com", whatsapp_id="5551234")
        assert customer.whatsapp_id == "5551234"
        assert customer.messenger_id is None
        assert customer.instagram_id is None

    def test_to_orm_roundtrip(self):
        customer = Customer.new(
            "Test",
            "test@example.com",
            phone="555-0001",
            whatsapp_id="wa001",
            messenger_id="msgr001",
        )
        orm = customer.to_orm()
        assert orm.name == "Test"
        assert orm.email == "test@example.com"
        assert orm.phone == "555-0001"
        assert orm.whatsapp_id == "wa001"
        assert orm.messenger_id == "msgr001"
        assert orm.instagram_id is None
        assert orm.is_active is True


class TestCustomerLinkModel:
    def test_new_link_defaults(self):
        link = CustomerLink.new(primary_customer_id="c1", linked_customer_id="c2")
        assert link.primary_customer_id == "c1"
        assert link.linked_customer_id == "c2"
        assert link.linked_by is None
        assert link.id != ""

    def test_new_link_with_admin(self):
        link = CustomerLink.new(
            primary_customer_id="c1",
            linked_customer_id="c2",
            linked_by="admin-id",
        )
        assert link.linked_by == "admin-id"

    def test_to_orm(self):
        link = CustomerLink.new("c1", "c2", "admin-id")
        orm = link.to_orm()
        assert orm.primary_customer_id == "c1"
        assert orm.linked_customer_id == "c2"
        assert orm.linked_by == "admin-id"
