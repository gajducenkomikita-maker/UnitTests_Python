import unittest

from order import MenuItem, OrderItem, PricingConfig, FoodOrder


class FoodOrderTestSuite(unittest.TestCase):

    def setUp(self):
        # Базові позиції меню
        self.pizza = MenuItem(code="PZ01", name="Pizza", price=150.00)
        self.coke = MenuItem(code="DRK1", name="Coca-Cola", price=30.00)

        # Базове замовлення (Subtotal: 330.00)
        self.order = FoodOrder()
        self.order.add_item(OrderItem(self.pizza, 2))
        self.order.add_item(OrderItem(self.coke, 1))

    # Тести валідації

    def test_menu_item_validation(self):
        """Тестує валідацію MenuItem (code, name, price > 0)."""
        with self.assertRaisesRegex(ValueError, "code is required"):
            MenuItem(code="", name="Burger", price=100)
        with self.assertRaisesRegex(ValueError, "name is required"):
            MenuItem(code="BRG1", name="", price=100)
        with self.assertRaisesRegex(ValueError, "price must be > 0"):
            MenuItem(code="BRG1", name="Burger", price=0.0)

    def test_order_item_validation(self):
        """Тестує валідацію OrderItem (quantity > 0)."""
        with self.assertRaisesRegex(ValueError, "quantity must be > 0"):
            OrderItem(self.pizza, 0)

    def test_add_item_type_validation(self):
        """Тестує валідацію типу для add_item."""
        with self.assertRaisesRegex(TypeError, "order_item must be OrderItem"):
            self.order.add_item(self.pizza)

    # Тести операцій з замовленням (Add, Merge, Remove)

    def test_add_different_items(self):
        """Перевіряє subtotal() після додавання нових позицій."""
        new_item = MenuItem(code="APP1", name="Apple Pie", price=50.0)
        self.order.add_item(OrderItem(new_item, 3))
        # 330.00 + 150.00 = 480.00
        self.assertEqual(self.order.subtotal(), 480.00)
        self.assertEqual(len(self.order.items), 3)

    def test_add_same_item_merges_quantity(self):
        """Перевіряє мерджинг кількості для однакових позицій."""
        self.order.add_item(OrderItem(self.pizza, 3))
        self.assertEqual(len(self.order.items), 2)
        pizza_item = next(it for it in self.order.items if it.menu_item.code == "PZ01")
        self.assertEqual(pizza_item.quantity, 5)
        self.assertEqual(self.order.subtotal(), 780.00)

    def test_remove_item_success(self):
        """Перевіряє успішне видалення позиції."""
        self.order.remove_item("DRK1")
        self.assertEqual(self.order.subtotal(), 300.00)
        self.assertEqual(len(self.order.items), 1)

    def test_remove_non_existent_item_raises_error(self):
        """Перевіряє помилку при видаленні неіснуючої позиції."""
        with self.assertRaisesRegex(ValueError, "item not found"):
            self.order.remove_item("NONEXISTENT")

    # Тести розрахунків

    def test_subtotal_calculation(self):
        """Тестує коректність subtotal()."""
        self.assertEqual(self.order.subtotal(), 330.00)

    def test_service_fee_applied(self):
        """Перевіряє коректність застосування сервісного збору (5%)."""
        # Subtotal = 330.00. Fee = 16.50. Total = 346.50
        self.assertEqual(self.order.service_fee_amount(self.order.subtotal()), 16.50)
        self.assertEqual(self.order.total(), 346.50)

    def test_promo_applied_after_service_fee(self):
        """Тестує застосування промокоду (10%) після сервісного збору."""
        self.order.apply_promo("FOOD10")
        # Final Total = 311.85
        self.assertEqual(self.order.total(), 311.85)

    def test_total_cannot_be_negative(self):
        """Перевіряє, що загальна сума не може бути < 0 (знижка 100%)."""
        config_100 = PricingConfig(promo_discounts={"BIGWIN": 100})
        order_100 = FoodOrder(pricing=config_100)
        order_100.add_item(OrderItem(self.pizza, 1))
        order_100.apply_promo("BIGWIN")
        self.assertEqual(order_100.total(), 0.00)

    # Тести промокодів

    def test_apply_valid_promo(self):
        """Перевіряє застосування валідного промокоду (5%) та округлення float."""
        self.order.apply_promo("SPRING5")
        self.assertEqual(self.order.applied_promo, "SPRING5")

        # 346.50 - 5% (17.33) = 329.17. Використовуємо assertAlmostEqual.
        self.assertAlmostEqual(self.order.total(), 329.18, places=2)

    def test_apply_invalid_promo_raises_error(self):
        """Перевіряє помилку при невалідному коді."""
        with self.assertRaisesRegex(ValueError, "invalid promo code"):
            self.order.apply_promo("BADCODE")

    def test_apply_empty_promo_raises_error(self):
        """Перевіряє помилку при порожньому коді."""
        with self.assertRaisesRegex(ValueError, "promo code must be non-empty"):
            self.order.apply_promo("")

    # Тести невалідної конфігурації

    def test_total_raises_error_on_invalid_service_fee(self):
        """Перевіряє помилку, якщо сервісний збір > 100%."""
        invalid_config = PricingConfig(service_fee_percent=101.0)
        invalid_order = FoodOrder(pricing=invalid_config)
        invalid_order.add_item(OrderItem(self.pizza, 1))

        with self.assertRaisesRegex(ValueError, "service fee out of range 0..100"):
            invalid_order.total()

    def test_apply_promo_raises_error_on_promo_out_of_range(self):
        """Перевіряє помилку, якщо промокод > 100% у конфігурації."""
        invalid_promo_config = PricingConfig(promo_discounts={"OVER100": 101})
        invalid_order = FoodOrder(pricing=invalid_promo_config)

        with self.assertRaisesRegex(ValueError, "configured promo out of range 0..100"):
            invalid_order.apply_promo("OVER100")

        # Перевірка, що total коректно розрахується, якщо не застосовувати невалідний промокод
        valid_order = FoodOrder(pricing=invalid_promo_config)
        valid_order.add_item(OrderItem(self.pizza, 1))
        self.assertAlmostEqual(valid_order.total(), 157.50)


if __name__ == "__main__":
    unittest.main()
