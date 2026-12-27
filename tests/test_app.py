from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest


@pytest.mark.parametrize('path',[Path('app.py'),*sorted(Path('pages').glob('*.py'))])
def test_page(path):
    page = AppTest.from_file(str(path.resolve()),default_timeout=40).run()
    assert not page.exception and not page.error
    if path.name == 'app.py':
        page.selectbox(key='filter_hour_band').select('Night').run()
        metrics = {m.label:m.value for m in page.metric}
        assert '21.52' in metrics['Margin per order'] and '-' in metrics['Margin per order']
        assert metrics['Repeat rate']=='85.72%'
        assert metrics['Delivered Orders']=='29,343'
        page.multiselect(key='filter_cities').set_value(['Mumbai'])
        page.multiselect(key='filter_weeks').set_value([3])
        page.multiselect(key='filter_groups').set_value(['control']).run()
        assert not page.exception
        assert next(m.value for m in page.metric if m.label=='Repeat rate') != '85.72%'
        page.multiselect(key='filter_weeks').set_value([]).run()
        assert not page.exception and page.warning


def test_reply():
    from src.chat import reply
    result = reply("Night margin per order by city")
    assert result["value"] == "−₹21.52"
    assert len(result["rows"]) == 4
    assert "error" in reply("Orders in Delhi")


def test_store():
    path = next(Path('pages').glob('01*'))
    page = AppTest.from_file(str(path.resolve()),default_timeout=30).run()
    page.multiselect(key='filter_cities').set_value(['Bengaluru']).run()
    box = page.selectbox[0]
    assert len(box.options)==4
    store = box.options[-1]
    box.select(store).run()
    assert page.selectbox[0].value==store and not page.exception


def test_day():
    page = AppTest.from_file(str(Path('app.py').resolve()),default_timeout=30).run()
    page.selectbox(key='filter_hour_band').select('Day').run()
    values = {m.label:m.value for m in page.metric}
    assert values['Margin per order']=='₹97.17'
    assert values['On-Time Delivery']=='66.58%'
    assert values['Average Order Value']=='₹575.30'


def test_evidence_downloads_and_counts():
    import pandas as pd

    page = AppTest.from_file(Path("pages/04_Answers_and_Quality.py").resolve(), default_timeout=30).run()
    assert not page.exception
    labels = {button.label for button in page.get("download_button")}
    assert {"Full report · PDF", "CFO memo · PDF", "AI judgment · Markdown"} <= labels
    answers = pd.read_csv("reports/Answer_Table.csv", dtype=str)
    assert answers.loc[answers.Question == "Q11", "Answer"].tolist() == ["102224"]
    assert answers.SQL_Query.str.strip().ne("").all() and answers.SQL_Query.notna().all()
    assert set(answers.Question) == {f"Q{i}" for i in range(1, 13)}
