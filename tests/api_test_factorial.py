import unittest
import requests


class TestFactorialAPI(unittest.TestCase):

    def test_factorial_calculation(self):
        url = "http://localhost:6464/factorial"
        payload = {"number": 7}
        response = requests.post(url, json=payload)
        # Failure-analysis instrumentation; it does not change the test assertions.
        self._ai_request_context = {"url": url, "method": "POST", "payload": payload}
        self._ai_response_context = {"status_code": response.status_code, "body": response.text[:4000]}
        self._ai_expected_result = "200"
        self._ai_actual_result = str(response.status_code)

        self.assertEqual(response.status_code, 200, "API call failed")

        data = response.json()
        calculated_result = data.get("answer")
        expected_result = 5040
        self.assertEqual(calculated_result, expected_result, "Unexpected result")


if __name__ == "__main__":
    unittest.main()
