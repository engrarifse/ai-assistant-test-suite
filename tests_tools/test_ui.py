"""End-to-end tests of the chat page with Playwright in a real browser."""
import re

import pytest
from playwright.sync_api import Error, expect, sync_playwright


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Error:
            browser = p.chromium.launch(channel="msedge")  # Edge is part of Windows, so no download is needed
        yield browser
        browser.close()


@pytest.fixture
def page(browser, address):
    page = browser.new_page()
    page.goto(address)
    yield page
    page.close()


def ask(page, question):
    page.get_by_label("Your question about the Norvek C20").fill(question)
    page.get_by_role("button", name="Ask").click()


def test_customer_gets_answer_and_sources(page):
    ask(page, "What supply voltage does the camera need?")
    expect(page.locator("#answer")).to_have_text("The camera needs 24 V DC.")
    expect(page.locator("#sources")).to_have_text(re.compile(r"Manual sections: .*\b3\b"))
    expect(page.get_by_role("button", name="Ask")).to_be_enabled()


def test_code_in_an_answer_is_not_run(page):
    ask(page, "How do I clean the front glass?")
    expect(page.locator("#answer")).to_contain_text("<img src=x")
    assert page.locator("#answer img").count() == 0
    expect(page).to_have_title("Camera assistant")


def test_customer_sees_a_message_when_the_model_is_down(page):
    ask(page, "What does E04 mean?")
    expect(page.locator("#answer")).to_have_text("The assistant is not available. Please try again later.")
