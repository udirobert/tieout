"""Offline budget tests. No inference requests or provider configuration."""

import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

from ple_glm_pilot import CAP, FIRE, GLM, JUDGE, ROUTING, Gate


def reply(reason="stop"):
  return 200, {
      "usage": {"prompt_tokens": 1000, "completion_tokens": 500,
                "prompt_tokens_details": {"cached_tokens": 800}},
      "choices": [{"finish_reason": reason, "message": {}}],
  }


class BudgetTest(unittest.TestCase):
  def setUp(self):
    self.journal = tempfile.TemporaryFile(mode="w+")
    self.addCleanup(self.journal.close)
    self.call = Mock(return_value=reply())
    self.gate = Gate(self.journal, self.call)
    self.gate.task = ROUTING

  def ask(self, model=GLM, **fields):
    return self.gate.request(model, dict(model=model, **fields))[0]

  def test_cache_savings_never_fund_an_extra_call(self):
    self.assertEqual(self.ask(), 200)
    self.assertEqual((self.gate.charged, self.gate.estimate), (40000, 30400))
    self.gate.task = FIRE
    self.assertEqual(self.ask(JUDGE), 200)
    self.assertEqual((self.gate.charged, self.gate.estimate), (85000, 71400))
    self.journal.seek(0)
    rows = list(map(json.loads, self.journal))
    self.assertEqual([r["authorized_units"] for r in rows],
                     [55000000, 40000, 8440000, 85000])

  def test_only_one_request_can_take_last_reservation(self):
    self.gate.charged = CAP - 55000000
    with ThreadPoolExecutor(max_workers=2) as pool:
      codes = list(pool.map(self.ask, [GLM, GLM]))
    self.assertEqual(sorted(codes), [200, 403])
    self.call.assert_called_once()
    self.assertLessEqual(self.gate.charged, CAP)

  def test_uncertain_billing_keeps_full_reservation_and_stops(self):
    for failure in (TimeoutError(), (200, {}), (500, None)):
      with self.subTest(failure=failure):
        call = Mock(side_effect=[failure])
        gate = Gate(self.journal, call)
        gate.task = FIRE
        for model in (JUDGE, GLM):
          self.assertEqual(gate.request(model, {"model": model})[0], 403)
        self.assertEqual(gate.charged, 8400000)
        call.assert_called_once()

  def test_stall_latches_before_third_request(self):
    self.call.return_value = reply("length")
    self.assertEqual([self.ask() for _ in range(3)], [200, 403, 403])
    self.assertEqual(self.call.call_count, 2)

  def test_invalid_request_never_reaches_provider(self):
    for model, body in [(JUDGE, {}), (GLM, {"model": JUDGE}),
                        (GLM, {"model": GLM, "stream": True}),
                        (GLM, {"model": GLM, "n": 2})]:
      gate = Gate(self.journal, self.call)
      gate.task = ROUTING
      self.assertEqual(gate.request(model, body)[0], 403)
    self.call.assert_not_called()
