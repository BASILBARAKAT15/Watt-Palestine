from ml.preprocessing import clean, FEATURES
from ml.generate_demo_data import generate
from ml.train_model import split, train


def test_pipeline():
    d = clean(generate(240), demo=True)
    assert d.is_synthetic.all()
    assert not set(FEATURES).intersection(
        {"bill_ils", "kwh", "household_id", "energy_ils"}
    )
    a, b = split(d)
    assert a.end.max() <= b.period_start.min()
    a, b = split(d, True)
    assert set(a.household_id).isdisjoint(b.household_id)
    assert len(train(d, demo=True, save=False)["metrics"]) == 6
    assert not train(d.iloc[:0], save=False)["ready"]
