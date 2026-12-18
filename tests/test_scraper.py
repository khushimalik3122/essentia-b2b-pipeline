import unittest

from src.scraper import extract_signals, find_career_links


class ScraperTests(unittest.TestCase):
    def test_extracts_whole_word_technology_signals(self):
        html = """
        <html><body>
          <p>We use Python, AWS, AI-powered insights, and machine learning.</p>
          <p>Details are available on our training and email pages.</p>
        </body></html>
        """

        signals, _ = extract_signals(html)

        self.assertEqual(signals, ["ai", "aws", "machine learning", "python"])

    def test_only_extracts_roles_from_career_pages(self):
        html = """
        <a href="/jobs/staff-software-engineer">Staff Software Engineer — Apply</a>
        <a href="/jobs/marketing-manager">Senior Marketing Manager</a>
        <a href="/docs/ai">AI writing platform</a>
        """

        _, homepage_jobs = extract_signals(html)
        _, career_jobs = extract_signals(html, include_jobs=True)

        self.assertEqual(homepage_jobs, [])
        self.assertEqual(career_jobs, ["Staff Software Engineer — Apply"])

    def test_discovers_career_links(self):
        html = """
        <a href="/company/careers">View open positions</a>
        <a href="/docs/jobs-api">Jobs API docs</a>
        """

        links = find_career_links(html, "https://example.com/")

        self.assertIn("https://example.com/company/careers", links)
        self.assertNotIn("https://example.com/docs/jobs-api", links)


if __name__ == "__main__":
    unittest.main()
