"""What a payee is called when the bank left its name out of some of its payments."""

from cashflow.web.ui_data import payee_names


def row(name, dkey, party):
    return {"name": name, "dkey": dkey, "party": party}


SLIP = row("Business K (name withheld)", "id:1|BOLETO|out", "id:1|out")
PIX = row("Pix", "id:1|PIX|out", "id:1|out")


def test_a_bare_pix_takes_the_name_of_the_same_payee():
    assert len(set(payee_names([SLIP, PIX], [SLIP, PIX]).values())) == 1


def test_also_when_only_the_pix_is_asked_about():
    assert "K" in payee_names([PIX], [PIX, SLIP])["id:1|PIX|out"]


def test_another_payee_never_lends_its_name():
    other = row("Business Q (name withheld)", "id:2|BOLETO|out", "id:2|out")
    assert payee_names([PIX], [PIX, other]) == {"id:1|PIX|out": "Pix"}


def test_a_row_decided_on_its_own_is_left_alone():
    lone = row("Pix", "row:9", "row:9")
    assert payee_names([lone], [lone, SLIP]) == {"row:9": "Pix"}
