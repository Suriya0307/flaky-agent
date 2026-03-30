import random
import time

def test_flaky_payment():
    time.sleep(random.uniform(0, 1))
    assert random.choice([True, False])