from price_tracker.cli import select_tasks


def test_select_all():
    assert len(select_tasks("all", None, ["Croma", "Flipkart"])) == 20


def test_select_category_and_filter():
    tasks = select_tasks("Phones", ["iphone"], ["Croma"])
    assert [t.product for t in tasks] == ["iPhone 17"]


def test_select_nothing():
    assert select_tasks("Laptops", ["iphone"], ["Croma"]) == []
