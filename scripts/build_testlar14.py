#!/usr/bin/env python3
"""Build IELTS Full Mock Tests 19 and 20 from the source pack in TESTLAR/14.

The pack holds two listening booklets with their audio (TEST 1/2 (JF)), six
reading passages ("Day N" handouts, two of each passage number), two Task 1
charts and two Task 2 prompts.  Mock Test 19 takes the bar chart and the
smartphone essay, which the pack marks as Task 1 / Task 2 of the next exam.

Neither listening booklet carries an answer key, so the listening answers
below were taken from the recordings, and the reading handouts have no key
either, so those answers come from the passages.  Part 1 of the TEST 1
booklet is a picture without a text layer, so its form is transcribed here;
the campsite map (Q11-16) is lifted from page 2 of the same booklet.  The
audio is re-encoded to 128 kbps as listening19.mp3 / listening20.mp3 (the
320 kbps originals stay out of git, like the rest of the raw pack).
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "TESTLAR" / "14"
DATA = ROOT / "data" / "cambridge"
IMAGES = DATA / "images"

TFNG = [(x, x.title()) for x in ("TRUE", "FALSE", "NOT GIVEN")]
YNNG = [(x, x.title()) for x in ("YES", "NO", "NOT GIVEN")]


def options(items):
    return [{"key": str(key), "text": text} for key, text in items]


def question(order, text, answer, choices=(), kind=None, word_limit=0):
    return {
        "order": order,
        "text": text,
        "question_type": kind or ("mcq" if choices else "gap_fill"),
        "correct_answer": str(answer),
        "options": options(choices),
        "explanation": "",
        "word_limit": word_limit,
        "model_answer": "",
    }


def add(qs, first, prompts, answers, heading="", choices=(), kind=None):
    """Append a run of questions numbered from `first`; the group heading
    ("[Title] Instructions") goes on the first one only."""
    for offset, (prompt, answer) in enumerate(zip(prompts, answers)):
        prefix = heading + "\n" if heading and offset == 0 else ""
        qs.append(question(first + offset, prefix + prompt, answer, choices, kind))


def mcq_run(qs, first, heading, items):
    for offset, (prompt, answer, choices) in enumerate(items):
        prefix = heading + "\n" if offset == 0 else ""
        qs.append(question(first + offset, prefix + prompt, answer, choices))


def choose_two(qs, first, heading, answer, choices):
    # Both rows carry the same "X/Y" answer: grade_answers() accepts the two
    # letters in either order and never counts the same letter twice.
    qs.append(question(first, heading, answer, choices))
    qs.append(question(first + 1, "Select the second answer.", answer, choices))


def lettered(letters, texts):
    return [(c, t) for c, t in zip(letters, texts)]


def pdf_text(name):
    return subprocess.check_output(
        ["pdftotext", "-layout", str(SOURCE / name), "-"], text=True
    ).replace("\f", "\n")


def clean(text):
    text = re.sub(r"(?<=\w)- (?=\w)", "", text)
    return re.sub(r"\s+", " ", text).strip()


def fix(text, fixes):
    """Correct the handouts' typos; a line break may fall anywhere inside `old`."""
    for old, new in fixes:
        pattern = r"\s+".join(re.escape(word) for word in old.split())
        text, count = re.subn(pattern, new.replace("\\", r"\\"), text)
        assert count, old
    return text


def blocks(raw):
    """Paragraphs separated by blank lines.  A page break also leaves a blank
    line, even mid-sentence, so a block that does not end a sentence is
    joined to the next one."""
    out = []
    for block in re.split(r"\n\s*\n", raw.strip()):
        lines = [l.strip() for l in block.splitlines() if l.strip() and not re.fullmatch(r"\d+", l.strip())]
        text = clean(" ".join(lines))
        if not text:
            continue
        if out and not re.search(r"[.?!:'’\")]$", out[-1]):
            out[-1] = clean(out[-1] + " " + text)
        else:
            out.append(text)
    return out


def plain_passage(title, raw, subtitle="", fixes=()):
    """Paragraphs separated by blank lines in the PDF (or, for the passages
    that set no blank lines between paragraphs, in the transcription)."""
    out = [f"<h2>{html.escape(title)}</h2>"]
    if subtitle:
        out.append(f"<p><em>{html.escape(subtitle)}</em></p>")
    for text in blocks(raw):
        for old, new in fixes:
            text = text.replace(old, new)
        out.append(f"<p>{html.escape(text)}</p>")
    return "".join(out)


def lettered_passage(title, raw, letters, intro=""):
    """Paragraphs that start with a section letter (A, B, ...) at the left
    margin; a blank line inside a section is a second paragraph of it."""
    pattern = rf"^\s*([{letters}])\s+(?=[A-Z'‘])"
    parts = re.split(pattern, raw.strip(), flags=re.M)
    out = [f"<h2>{html.escape(title)}</h2>"]
    if intro:
        out.append(f"<p><em>{html.escape(intro)}</em></p>")
    for letter, body in zip(parts[1::2], parts[2::2]):
        for n, text in enumerate(blocks(body)):
            label = f"<strong>{letter}</strong>&nbsp;&nbsp;" if n == 0 else ""
            out.append(f"<p>{label}{html.escape(text)}</p>")
    return "".join(out)


def between(text, start, end):
    i = text.index(start) + len(start)
    return text[i:text.index(end, i)]


def split_before(raw, starts):
    """These handouts set paragraphs without blank lines between them; put a
    blank line before each paragraph's opening words."""
    for start in starts:
        assert raw.count(start) == 1, start
        raw = raw.replace(start, "\n\n" + start)
    return raw


def word_bank(items):
    spans = "".join(f"<span><strong>{c}</strong> {html.escape(t)}</span>" for c, t in items)
    return f'<div class="summary-word-bank">{spans}</div>'


# --------------------------------------------------------------------------
# Mock Test 19: TEST 1 (JF) + Rubber / Decision Fatigue / The Pirahã
# --------------------------------------------------------------------------

# Keys taken from the recordings (see the module docstring).
LISTENING19_ANSWERS = {
    1: "WX717435T/WX 717435T/WX 717 435T/WX717 435T", 2: "April 30th/30th April/30 April/April 30/30.04/30/04", 3: "bike/bicycle",
    4: "Compucan", 5: "560", 6: "keyboard", 7: "family", 8: "train", 9: "seat", 10: "report",
    11: "A", 12: "C", 13: "G", 14: "D", 15: "F", 16: "H",
    17: "A/E", 18: "A/E", 19: "B/D", 20: "B/D",
    21: "B", 22: "A", 23: "B", 24: "C",
    25: "C", 26: "B", 27: "A", 28: "F", 29: "H", 30: "G",
    31: "coconut", 32: "stones", 33: "belt", 34: "sour", 35: "biscuits",
    36: "fertiliser/fertilizer", 37: "celebration", 38: "harp", 39: "ropes/rope", 40: "houses/homes",
}
LISTENING20_ANSWERS = {
    1: "14 September/September 14/14th September/September 14th/14th/14", 2: "835", 3: "school",
    4: "deck", 5: "river", 6: "towels", 7: "garage", 8: "Chinese", 9: "200", 10: "July",
    11: "B", 12: "A", 13: "C", 14: "B", 15: "C",
    16: "C", 17: "F", 18: "B", 19: "A", 20: "G",
    21: "B", 22: "B", 23: "C", 24: "A", 25: "A/E", 26: "A/E",
    27: "D", 28: "A", 29: "E", 30: "C",
    31: "jokes", 32: "groups", 33: "parents", 34: "action", 35: "adults",
    36: "creative", 37: "gender", 38: "change", 39: "pictures", 40: "danger",
}


def listening19():
    a = LISTENING19_ANSWERS
    qs = []
    add(qs, 1, [
        "Policy number: ___", "Date of birth: ___ 1972", "Previous claims in last 3 years: stolen ___ (last year)",
        "Where purchased: ___", "Approximate value: £___", "Description of damage: the laptop's ___ doesn't work",
        "Item is for: ___ use", "Description of accident: the client was on a ___ when the accident happened",
        "The laptop was on a ___ and a box fell on it", "Action to be taken: client to obtain a ___ about the damage from a dealer",
    ], [a[n] for n in range(1, 11)],
        "[Corton Insurance – New claim form] Complete the form. Write ONE WORD AND/OR A NUMBER for each answer.")

    places = lettered("ABCDEFGH", [""] * 8)
    add(qs, 11, ["Toilet block", "Shower block", "Tent site", "Cabins", "Barbecue area", "Bike trail"],
        [a[n] for n in range(11, 17)],
        "[Forest Lake Campsite] Label the map. Write the correct letter, A-H, next to Questions 11-16.",
        places, "matching")
    choose_two(qs, 17, "Choose TWO letters, A-E.\nWhich TWO items is it recommended that campers bring?", a[17], [
        ("A", "earplugs"), ("B", "sunscreen"), ("C", "swimming toy"), ("D", "torch"), ("E", "boots"),
    ])
    choose_two(qs, 19, "Choose TWO letters, A-E.\nWhich are the TWO most popular concert items, according to the organiser?", a[19], [
        ("A", "acting"), ("B", "dancing"), ("C", "poetry recital"), ("D", "singing"), ("E", "storytelling"),
    ])

    mcq_run(qs, 21, "[Dolphin presentation] Choose the correct letter, A, B or C.", [
        ("What is the students' purpose in mentioning the way dolphins make sounds?", a[21], [
            ("A", "to show comparison with human speech"), ("B", "to show the unusual anatomy of a dolphin's head"),
            ("C", "to show recent developments in understanding the meaning of the sounds")]),
        ("According to Fran, Hector's dolphins are unaffected by", a[22], [
            ("A", "tourist numbers."), ("B", "the threat from fishing nets."), ("C", "their slow breeding rate.")]),
        ("The New Zealand Government set up a marine sanctuary", a[23], [
            ("A", "because of public pressure."), ("B", "as a result of scientific research."), ("C", "to protect a dolphin feeding ground.")]),
        ("Where is the largest population of Hector's dolphins in New Zealand?", a[24], [
            ("A", "the east coast"), ("B", "Southland"), ("C", "the west coast")]),
    ])
    traits = lettered("ABCDEFGH", [
        "swim along behind boats", "swim in unusually large groups", "live along New Zealand's entire coastline",
        "swim beneath slow-moving boats", "tend to be solitary", "live only off New Zealand's northwest coast",
        "are the second largest dolphin species in New Zealand", "are seen mostly in Kaikoura"])
    add(qs, 25, ["Common dolphins", "Dusky dolphins", "Hector's dolphins", "Maui's dolphins", "Orcas", "Bottle-nose dolphins"],
        [a[n] for n in range(25, 31)],
        "Which special characteristic does each of the following types of dolphins have? Write the correct letter, A-H.",
        traits, "matching")

    add(qs, 31, [
        "has a fruit resembling a ___ (female trees only)",
        "fix ___ to the tree trunks to help them climb",
        "keep their tools attached to a ___",
        "quickly becomes ___ if left unprocessed",
        "It can be made into sugary ___",
        "The leaf is used as garden ___",
        "for brightly decorated hats worn at a ___",
        "for a musical instrument which sounds like a ___",
        "The stalk is used to make ___",
        "The trunk is used in the construction of ___",
    ], [a[n] for n in range(31, 41)],
        "[The Lontar Palm] Complete the notes. Write ONE WORD ONLY for each answer.")
    return qs


def listening19_notes():
    return {
        "1": """<div class="notes-table-wrap"><table class="notes-table">
<tr><td>Customer name:</td><td>Andrew Smith</td></tr>
<tr><td>Policy number:</td><td>[[1]]</td></tr>
<tr><td>Email address:</td><td>asmith@fastmail.com</td></tr>
<tr><td>Date of birth:</td><td>[[2]] 1972</td></tr>
<tr><td>Previous claims in last 3 years:</td><td>stolen [[3]] (last year)</td></tr>
<tr><td>New claim:</td><td>laptop</td></tr>
<tr><td>Where purchased:</td><td>[[4]]</td></tr>
<tr><td>Approximate value:</td><td>£ [[5]]</td></tr>
<tr><td>Description of damage:</td><td>the laptop's [[6]] doesn't work</td></tr>
<tr><td>Item is for:</td><td>[[7]] use</td></tr>
<tr><td>Description of accident:</td><td>The client was on a [[8]] when the accident happened.<br>The laptop was on a [[9]] and a box fell on it.</td></tr>
<tr><td>Action to be taken:</td><td>Client to obtain a [[10]] about the damage from a dealer</td></tr>
</table></div>""",
        "31": """<p><strong>The tree</strong></p>
<ul>
<li>grows on Rote, an Indonesian island</li>
<li>is known as the tree of life</li>
<li>produces delicious juice</li>
<li>has a fruit resembling a [[31]] (female trees only)</li>
</ul>
<p><strong>People climbing the tree</strong></p>
<ul>
<li>fix [[32]] to the tree trunks to help them climb</li>
<li>keep their tools attached to a [[33]]</li>
<li>often own particular trees</li>
<li>contribute to the upkeep of the communal fence</li>
</ul>
<p><strong>Using the juice</strong></p>
<ul>
<li>quickly becomes [[34]] if left unprocessed</li>
<li>a concentrated form of it is drunk in the rainy season</li>
<li>it can be made into sugary [[35]]</li>
</ul>
<p><strong>Using other parts of the tree</strong></p>
<p>The leaf is used:</p>
<ul>
<li>to make containers, bags and roofing</li>
<li>as garden [[36]]</li>
<li>for brightly decorated hats worn at a [[37]]</li>
<li>for a musical instrument which sounds like a [[38]]</li>
</ul>
<ul>
<li>The stalk is used to make [[39]]</li>
<li>The trunk is used in the construction of [[40]]</li>
</ul>""",
    }


def reading19_content():
    rubber = pdf_text("Day 3 P1 Rubber.pdf")
    rubber = between(rubber, "T and W Musgrove discuss the origins and early uses of rubber", "Questions 1")
    rubber = split_before(rubber, ["The first description of latex", "In 1818 a British", "Rubber goods could now",
                                   "One of the most important rubber"])

    fatigue = pdf_text("Day 4 P2 DEcision fatigue.pdf")
    fatigue = between(fatigue, "Decision Fatigue\n", "Questions 14")
    intro, fatigue = fatigue.split("\nA    No matter", 1)
    # Section D runs over a page break; drop the page number so it stays one paragraph.
    fatigue = re.sub(r"\s*\n[ \t]*7[ \t]*\n\s*", "\n", "A    No matter" + fatigue)
    fatigue = fix(fatigue, [
        ("more strongly white impulse", "more strongly while impulse"),
        ("It's a slate that", "It's a state that"),
        ("from a kind of foods", "from all kinds of foods"),
        ("resisted national bias", "resisted irrational bias"),
        ("the amygdale,", "the amygdala,"),
    ])
    intro = fix(intro, [("avoid making\ndecision or", "avoid making\ndecisions or")])

    piraha = pdf_text("Day 1 Passage 3 Piraha.pdf")
    piraha = between(piraha, "The Pirahä language has stirred up debate among experts", "Questions 27")
    piraha = re.sub(r"Pirah[äaã]?(?![a-z])", "Pirahã", piraha)
    piraha = split_before(piraha, ["During the time he spent"])
    piraha = fix(piraha, [
        ("Aborigines-like", "Aborigines - like"),
        ("counting.However", "counting. However"),
        ("'hoi,", "'hoi',"),
        ("'when I was a child.", "'when I was a child'."),
    ])
    return (
        plain_passage("Rubber", rubber, "T and W Musgrove discuss the origins and early uses of rubber",
                      fixes=[("tum out", "turn out")])
        + lettered_passage("Decision Fatigue", fatigue, "A-G", clean(intro))
        + plain_passage("The Pirahã people of Brazil", piraha, "The Pirahã language has stirred up debate among experts")
    )


def reading19():
    qs = []
    add(qs, 1, [
        "Rubber plants grow only in certain regions of the world.",
        "Rubber was extracted in Mexico as early as the sixth century.",
        "Rubber from the Castilla elastica plant is of poorer quality than that from the Para plant.",
        "A French mathematician inspired real interest in rubber amongst Europeans.",
        "The process of vulcanisation was discovered by accident.",
        "Imports of crude rubber into Britain fell during the nineteenth century.",
    ], ["FALSE", "TRUE", "NOT GIVEN", "TRUE", "NOT GIVEN", "FALSE"],
        "[Rubber] Do the following statements agree with the information given in Reading Passage 1? Write TRUE, FALSE or NOT GIVEN.",
        TFNG)
    add(qs, 7, [
        "In 1818, ___ was produced using rubber",
        "in 1820 a machine was invented for recycling ___ of rubber",
        "could turn either soft or ___ depending on the temperature",
        "in 1839 a new process to ___ the substance greatly increased its potential",
        "rubber was used in the creation of the ___ that were used in industry",
        "in 1888 the ___ was developed",
        "a few years later the ___ of the motor car began",
    ], ["waterproof cloth", "waste strips", "rigid", "stabilise/stabilize", "steam engines",
        "pneumatic tyre/pneumatic tire/first pneumatic tyre", "mass production"],
        "[The Commercial Development of Rubber] Complete the summary. Choose NO MORE THAN THREE WORDS from the passage for each answer.")

    sections = lettered("ABCDEFG", [f"Section {c}" for c in "ABCDEFG"])
    add(qs, 14, [
        "research in which two substances that tasted alike had different effects on the subjects",
        "an instance where controlling emotions while viewing something upsetting led to a lack of perseverance in other activities",
        "an explanation of why it is important to eat something before making a decision at the end of the day",
        "a reference to a researcher who was not initially convinced of the effect of glucose",
        "an account of research that mirrored an experience the researcher had in his personal life",
        "an example of how the location of products in a shop can be used to take advantage of 'decision fatigue'",
    ], "EBGFCD",
        "[Decision Fatigue] Reading Passage 2 has seven sections, A-G. Which section contains the following information?",
        sections, "matching")
    add(qs, 20, [
        "Even when people attempt to be ___ , they experience 'decision fatigue'",
        "They are not aware of how ___ they are",
        "the brain seeks ___ in order to conserve energy",
    ], ["rational", "tired", "shortcuts"],
        "[The biological price of decision-making] Complete the summary. Choose ONE WORD ONLY from the passage for each answer.")
    researchers = lettered("ABC", ["Roy F. Baumeister", "Jonathan Levav", "Todd Heatherton"])
    add(qs, 23, [
        "The energy people have for exercising willpower is limited.",
        "Even an unpleasant substance had a positive effect on willpower.",
        "People's responses to images changed after having to exercise self-control.",
        "The sequence of options presented to consumers could be used to the consumers' disadvantage.",
    ], "AACB",
        "Match each statement with the correct researcher, A, B or C. NB You may use any letter more than once.",
        researchers, "matching")

    mcq_run(qs, 27, "[The Pirahã people of Brazil] Choose the correct letter, A, B, C or D.", [
        ("What are we told about Daniel Everett in the first paragraph?", "D", [
            ("A", "He has lived among the Pirahã since 1977."), ("B", "It took him seven years to learn the Pirahã language."),
            ("C", "No one would publish his research for three decades."), ("D", "Studying the Pirahã language is the focus of his work.")]),
        ("Which of the following is the best summary of the second paragraph?", "A", [
            ("A", "Humans are the only species to be linguistically creative."), ("B", "Humans, bees, birds and whales share a characteristic."),
            ("C", "Human language is not fully understood by scientists."), ("D", "Humans are the only species to use syntax.")]),
        ("Why does the writer refer to subordinate clauses?", "D", [
            ("A", "to criticise the general approach of linguistics"), ("B", "to compare two features of the Pirahã language"),
            ("C", "to explain why the Pirahã language is difficult to learn"), ("D", "to exemplify an unusual feature of the Pirahã language")]),
        ("What point does the writer make about the work of Whorf?", "B", [
            ("A", "He thought that numbers were common to all human languages."), ("B", "His theory might be supported by Everett's research."),
            ("C", "His research enabled him to find a new life among the Pirahã."), ("D", "He predicted that people like the Pirahã would never be found.")]),
        ("The writer refers to the Warlpiri people in order to", "D", [
            ("A", "suggest that the Pirahã be taught to count in English."), ("B", "show how tribal peoples learn a foreign language."),
            ("C", "compare counting in English and Portuguese."), ("D", "illustrate the uniqueness of the Pirahã.")]),
        ("What is Everett's point about the Pirahã's intellectual capacities?", "B", [
            ("A", "Pirahã students have not graduated from universities."), ("B", "He does not want people to criticise their intelligence."),
            ("C", "Their isolation makes it difficult to evaluate their intelligence."), ("D", "He believes their language is more complex than their neighbours'.")]),
    ])
    words = lettered("ABCDEFGHI", ["present", "past", "time", "future", "culture", "grammar", "art", "individuality", "children"])
    add(qs, 33, [
        "a group's language is a product of their ...",
        "the Pirahã only place value on the ...",
        "and have no ... to describe completed events",
        "they do not celebrate ...",
    ], "EAFH", "[Everett's explanation] Complete the summary using the list of words, A-I.", words, "matching")
    add(qs, 37, [
        "Everett was surprised by the way his research was greeted.",
        "Chomsky has been critical of Everett's research methodology.",
        "If 'recursion' as a universal concept is disproved, Chomsky's ideas about language would be wrong.",
        "The Pirahã will benefit from their new-found status among academics.",
    ], ["NO", "NOT GIVEN", "YES", "NO"],
        "Do the following statements agree with the views of the writer in Reading Passage 3? Write YES, NO or NOT GIVEN.",
        YNNG)
    return qs


def reading19_notes():
    return {
        "7": """<p>Early European travellers gave accounts of various rubber objects in use in Central and South America, and these accounts created interest in the commercial exploitation of rubber. In 1818, [[7]] was produced using rubber, and in 1820 a machine was invented for recycling [[8]] of rubber. Over the next few years, other attempts were made to improve rubber, but some problems remained. For example, rubber products smelt bad when they were dissolved, and could turn either soft or [[9]] depending on the temperature.</p>
<p>However, in 1839 a new process to [[10]] the substance greatly increased its potential. For example, rubber was used in the creation of the [[11]] that were used in industry during the Industrial Revolution. Then in 1888 the [[12]] was developed, and a few years later the [[13]] of the motor car began.</p>""",
        "20": """<p>Even when people attempt to be [[20]], they experience 'decision fatigue' if they make several decisions in a row. They are not aware of how [[21]] they are, but it is increasingly more difficult for their brains to make decisions as the day progresses. After making many decisions in one day, the brain seeks [[22]] in order to conserve energy. The person may fail to consider the consequences of their decision or not make a decision at all. Avoiding decisions reduces the immediate strain but can cause difficulties later.</p>""",
        "33": """<p>Everett believes that a group's language is a product of their [[33]] and thus language is infinitely varied. During the time he spent living among them, he observed that the Pirahã only place value on the [[34]] and have no [[35]] to describe completed events. Similarly, the types of names they use reflect the fact that they do not celebrate [[36]].</p>
""" + word_bank(lettered("ABCDEFGHI", ["present", "past", "time", "future", "culture", "grammar", "art", "individuality", "children"])),
    }


# --------------------------------------------------------------------------
# Mock Test 20: TEST 2 (JF) + The English Canal System / The Myth of the
# Eight-hour Sleep / Music soothes and awes
# --------------------------------------------------------------------------

def listening20():
    a = LISTENING20_ANSWERS
    qs = []
    add(qs, 1, [
        "Aster Cottage: available for week beginning ___",
        "Aster Cottage: cost for the week: $___",
        "Periwinkle Cottage: part of a building that was first used as a ___",
        "The living room leads out to the ___",
        "View of the ___ from the bedroom",
        "Bring our own ___",
        "Doesn't have a ___",
        "The owner recommends the ___ restaurant",
        "Deposit: $___",
        "Deadline for final payment: final day of ___",
    ], [a[n] for n in range(1, 11)],
        "[Holiday rental] Complete the notes. Write ONE WORD AND/OR A NUMBER for each answer.")

    mcq_run(qs, 11, "[Working for Johnson Jones] Choose the correct letter, A, B or C.", [
        ("What does Mark say first attracts people to working for Johnson Jones?", a[11], [
            ("A", "the pay"), ("B", "the staff discount"), ("C", "the working hours")]),
        ("Mark says the company is one of the country's most successful retailers because it", a[12], [
            ("A", "is focused on long-term planning."), ("B", "provides excellent customer service."), ("C", "offers value for money.")]),
        ("Mark says that because Johnson Jones is a partnership, the staff", a[13], [
            ("A", "are better trained."), ("B", "have better job security."), ("C", "are given more responsibility.")]),
        ("What is the typical annual bonus that partners receive?", a[14], [
            ("A", "8%"), ("B", "15%"), ("C", "20%")]),
        ("To qualify for the leisure and holiday facilities, partners must have worked for the company for", a[15], [
            ("A", "one year."), ("B", "six months."), ("C", "three months.")]),
    ])
    centres = lettered("ABCDEFG", [
        "available for celebrations and parties", "suitable for families with children",
        "regularly used by senior management", "also supplies food to the company's supermarkets",
        "spa facilities available", "similar to being in someone's home", "good for short breaks"])
    add(qs, 16, ["The Grange", "Meadow House", "Coombe Manor", "The Barn", "The Stable"],
        [a[n] for n in range(16, 21)],
        "[Staff Holiday Centres] What information is given about each of the following staff holiday centres? Choose FIVE answers from the box, A-G.",
        centres, "matching")

    mcq_run(qs, 21, "[The effect of music] Choose the correct letter, A, B or C.", [
        ("What is the topic of the research?", a[21], [
            ("A", "the effect of music on consumers"), ("B", "the effect of music on eating"), ("C", "the effect of music on the price of food")]),
        ("The research found that in the restaurant", a[22], [
            ("A", "the music is played everywhere."), ("B", "the music is played at a uniform volume level."), ("C", "the music is played at a certain time.")]),
        ("The first few questions in the questionnaire are", a[23], [
            ("A", "to understand people's taste in music."), ("B", "to clarify the research aim."), ("C", "to disguise the purpose of the survey.")]),
        ("The questions in the questionnaire came from", a[24], [
            ("A", "a previous study."), ("B", "a professional dictionary."), ("C", "the student herself.")]),
    ])
    choose_two(qs, 25, "Choose TWO letters, A-E.\nWhat are the TWO main reasons given for choosing a restaurant?", a[25], [
        ("A", "competitors nearby"), ("B", "environment"), ("C", "transport facilities"), ("D", "service"), ("E", "seat capacity"),
    ])
    attitudes = lettered("ABCDEF", [
        "people will spend more money in the restaurant", "people don't even notice the music",
        "people will come back again", "people don't think the restaurant is worth the price",
        "people will leave the restaurant right after eating", "people don't like the restaurant at all"])
    add(qs, 27, ["no music", "jazz", "classical music", "pop music"], [a[n] for n in range(27, 31)],
        "What is people's attitude towards the following music? Choose FOUR answers from the box, A-F.",
        attitudes, "matching")

    add(qs, 31, [
        "the types of ___ told in the playground",
        "Children were interviewed at school in small ___",
        "A 'humour diary' was kept by some ___ for six months",
        "when they don't know what ___ to take",
        "when people, especially ___, look foolish",
        "laughter is connected with the opportunity to be ___",
        "What children find funny depends very little on their ___",
        "There has been little ___ in children's humour",
        "humour shown in ___ in the media",
        "humour which is based on ___, since they know it's unreal",
    ], [a[n] for n in range(31, 41)],
        "[Research on children's humour] Complete the notes. Write ONE WORD ONLY for each answer.")
    return qs


def listening20_notes():
    return {
        "1": """<ul><li>Owners' name: Carol and Dave Marriott</li></ul>
<p><strong>Aster Cottage</strong></p>
<ul>
<li>Available for week beginning [[1]]</li>
<li>Cost for the week: $[[2]]</li>
</ul>
<p><strong>Periwinkle Cottage</strong></p>
<ul>
<li>The same price as Aster Cottage last year</li>
<li>Part of a building that was first used as a [[3]]</li>
<li>The living room leads out to the [[4]]</li>
<li>View of the [[5]] from the bedroom</li>
<li>Bring our own [[6]]</li>
<li>Doesn't have a [[7]]</li>
</ul>
<p><strong>The town</strong></p>
<ul>
<li>The owner recommends the [[8]] restaurant</li>
<li>The town is well known for its antique shops</li>
</ul>
<p><strong>Payment</strong></p>
<ul>
<li>Deposit: $[[9]]</li>
<li>Deadline for final payment: final day of [[10]]</li>
</ul>""",
        "31": """<p><strong>Aim of study</strong></p>
<ul>
<li>to find out what children laugh at in school and at home, e.g. the types of [[31]] told in the playground</li>
<li>humour on television at home</li>
</ul>
<p><strong>Methods</strong></p>
<ul>
<li>Children were interviewed at school in small [[32]]</li>
<li>A 'humour diary' was kept by some [[33]] for six months</li>
</ul>
<p><strong>Main findings</strong></p>
<p>Children laugh:</p>
<ul>
<li>when they don't know what [[34]] to take</li>
<li>when people do things which don't follow usual conventions</li>
<li>when people, especially [[35]], look foolish</li>
<li>In games and role plays, laughter is connected with the opportunity to be [[36]]</li>
</ul>
<p><strong>Other findings</strong></p>
<ul>
<li>What children find funny depends very little on their [[37]]</li>
<li>There has been little [[38]] in children's humour</li>
<li>Children still react positively to:
<ul><li>humour shown in [[39]] in the media</li>
<li>humour which is based on [[40]], since they know it's unreal</li></ul></li>
</ul>""",
    }


# The PDF repeats a broken line and drops letters at its line ends ("disappea",
# "urba", "lightin"), so the passage is transcribed here.
SLEEP = """
A We often worry about lying awake in the middle of the night - but it could be good for you. Indications from both science and history suggest that the eight-hour sleep may not be a natural or inborn pattern for humans. In the early 1990s, psychiatrist Thomas Wehr conducted research which implies just that.

Wehr kept a group of people in a darkened room for 14 hours a day for a month. It took some time for their sleep to regulate, but by the fourth week the subjects had settled into a very distinct sleeping pattern. First they slept for four hours, then woke for one or two hours before falling into a second four-hour sleep. Though sleep scientists were impressed by the implications of the study, the idea that we must sleep for eight consecutive hours persists amongst the general public.

B In 2001, historian Roger Ekirch of Virginia Tech University in the US published a paper drawn from 16 years of research, revealing historical evidence that humans used to sleep in two distinct periods of time each night. Ekirch's research found more than 500 references to a segmented sleeping pattern - in diaries, court records, medical books and literature, from the ancient Greeks to tribes in Nigeria. Much like Wehr's findings, these references describe a first sleep which began not long following sunset. Then there was a waking period of one or two hours and after that a second sleep. During the waking period, people could be quite active. They sometimes got up and moved around the house, although most people stayed in bed, and perhaps read or wrote if they had enough money for candles. In many historic accounts, Ekirch found that people used the time that they were awake between periods of sleep to think about and attempt to analyse their dreams.

In his book, Evening's Empire, historian Craig Koslofsky suggests an explanation for this divided sleep pattern in Europe. 'Associations with night before the 17th century were not good,' he writes. He goes on to explain that the streets of the cities and towns at night were often populated by thieves or worse. The streets at night consequently scared many people. Even the wealthy, who could afford to light their way, had better things to spend their money on. There was no prestige or social value associated with staying up all night.

C Ekirch found that references to the first and second sleep started to disappear during the late 17th century. The pattern began to alter first among the urban upper classes in northern Europe and, over the course of the next 200 years, began changing amongst the rest of Western society. By the 1920s, the idea of a first and second sleep had receded entirely from our social consciousness. Ekirch attributes the initial shift to improvements in street and home lighting.

In 1667, Paris became the first city in the world to light its streets, using wax candles in glass lamps. It was followed by another French city, Lille, in the same year and by Amsterdam in Holland two years later, where a much more efficient oil-powered lamp was developed. London didn't light its streets until 1684, but by the end of the 17th century, more than 50 of Europe's major towns and cities were lit at night. Coffee houses emerged as a fashionable phenomenon and many were open virtually around the clock. Going out at night became commonplace, and spending hours lying in bed was considered a waste of time. 'People were becoming increasingly time-conscious and sensitive to efficiency, certainly before the 19th century,' says Ekirch. 'But the Industrial Revolution intensified that attitude considerably.' Strong evidence of this shifting attitude is contained in a medical journal from 1829 which urged parents to force their children out of the pattern of first and second sleep.

D Today, most people seem to have adapted quite well to the eight-hour sleep, but Ekirch believes many sleeping problems may have roots in the human body's natural preference for divided sleep, as well as in difficulties caused by extended exposure to artificial light in the modern world. This could be the cause of a condition called sleep maintenance insomnia, where people wake during the night and have trouble getting back to sleep. The condition first appears in literature at the end of the 19th century, at the same time as accounts of interrupted sleep disappear.

E Sleep psychologist Gregg Jacobs says that the idea that we must sleep for an extended period of time could be damaging if it makes people who wake up in the night anxious, as this anxiety can itself discourage sleep and is likely to affect waking life too. Jacobs suggests that the waking period between sleeps, when people simply rested and relaxed, could have played an important part in the human capacity to regulate stress naturally.

Russell Foster, a professor of circadian (body clock) neuroscience at Oxford University in the UK, shares this point of view. 'Over 30% of the medical problems that doctors are faced with stem directly or indirectly from sleep. But sleep has been ignored in medical training, and there are very few centres where sleep is studied,' Foster says. He feels this needs to change.
"""


def reading20_content():
    canal = pdf_text("Day 5 P1 English canal system clean version.pdf")
    canal = between(canal, "The English canal system", "Questions 1-5")
    canal = fix(canal, [
        ("England in further than", "England is further than"),
        ("casier for", "easier for"),
        ("period\nwore insufficient", "period\nwere insufficient"),
        ("moat of England", "most of England"),
        ("Sluice gates wore located", "Sluice gates were located"),
        ("late-18th-contury", "late-18th-century"),
        ("industrial arena", "industrial areas"),
        ("builders of thin time", "builders of this time"),
        ("so several\nwore abandoned", "so several\nwere abandoned"),
        ("and\nsometime lived", "and\nsometimes lived"),
    ])

    music = pdf_text("Day 1 P3 Music soothes and awes.pdf")
    music = between(music, "researchers are using songs and\nsounds in novel ways", "Questions 27")
    music = fix(music, [("intensity\no pain", "intensity\nof pain")])
    return (
        plain_passage("The English canal system", canal)
        + lettered_passage("The Myth of the Eight-hour Sleep", SLEEP, "A-E")
        + plain_passage("Music soothes and awes – and may help us heal", music,
                        "Tapping into the brain's ability to process music, researchers are using songs and sounds in novel ways")
    )


def reading20():
    qs = []
    add(qs, 1, [
        "Larger rivers would have made the work of 18th-century hydraulic engineers more difficult.",
        "Merchants refused to pay the high costs associated with road transport.",
        "18th-century European and English canals were funded differently.",
        "Canals were narrower in some places than in others.",
        "The GDI tried to get support for canal closures.",
    ], ["TRUE", "NOT GIVEN", "TRUE", "TRUE", "FALSE"],
        "[The English canal system] Do the following statements agree with the information given in Reading Passage 1? Write TRUE, FALSE or NOT GIVEN.",
        TFNG)
    add(qs, 6, [
        "locks allowed canal boats to operate in regions that had ___",
        "a boat is shut in the ___ of the lock",
        "___ open or close to raise or lower the level of the water",
        "water levels have to be ___ before the boat can exit",
    ], ["hills", "central chamber", "sluice gates", "equal"],
        "[Canal locks] Complete the notes. Choose NO MORE THAN TWO WORDS from the passage for each answer.")
    add(qs, 10, [
        "Which group of people from outside the local community saw canals as a way of getting rich?",
        "In which geographical area did the canals make more money?",
        "What were the wrong kinds of areas to build profitable canals in?",
        "Who bought the canals that were not making a profit?",
    ], ["speculators", "northern England", "agricultural regions/agricultural", "railway companies"],
        "Answer the questions below. Choose NO MORE THAN TWO WORDS from the passage for each answer.")

    headings = lettered(["i", "ii", "iii", "iv", "v", "vi", "vii"], [
        "Historical reasons why interrupted sleep became uncommon",
        "Brain structures involved in sleep patterns",
        "Potential health issues related to sleep",
        "Famous cases in literature of sleep problems",
        "An analysis of old documents to discover sleep patterns",
        "Biological and environmental factors preventing people from falling asleep again",
        "Scientific evidence that divided sleep is a natural phenomenon",
    ])
    add(qs, 14, [f"Section {c}" for c in "ABCDE"], ["vii", "v", "i", "vi", "iii"],
        "[The Myth of the Eight-hour Sleep] Choose the correct heading for each section from the list of headings.",
        headings, "matching")
    researchers = lettered("ABCDE", ["Thomas Wehr", "Roger Ekirch", "Craig Koslofsky", "Gregg Jacobs", "Russell Foster"])
    add(qs, 19, [
        "In certain historical periods, the threat of criminal danger led to segmented sleep.",
        "Physicians should learn more about treating people with sleeping difficulties.",
        "Historically, when people experienced interrupted sleep, they used the waking periods at night for different activities.",
        "Technological changes in Europe made people more likely to sleep through the night.",
        "The belief that humans should have a long continuous sleep can be psychologically harmful.",
    ], "CEBBD",
        "Match each statement with the correct researcher, A-E. NB You may use any letter more than once.",
        researchers, "matching")
    add(qs, 24, [
        "People habitually went to bed early, soon after ___",
        "to consider, for example, the meaning of their ___",
        "people tended to stay at home at night because they feared ___ on largely unlit city streets",
    ], ["sunset", "dreams", "thieves"],
        "[Historical patterns of interrupted sleep] Complete the summary. Choose ONE WORD ONLY from the passage for each answer.")

    add(qs, 27, [
        "Dan Ellsey has been able to communicate through music since he was very young.",
        "Armies respond to music that is loud and rhythmic.",
        "Researchers have determined why people react so emotionally to music.",
        "Both music and speech are composed of sound segments.",
        "It is clear that song developed more quickly than speech.",
        "Emotional reactions to music have been scientifically demonstrated.",
    ], ["NO", "NOT GIVEN", "NO", "YES", "NOT GIVEN", "YES"],
        "[Music soothes and awes] Do the following statements agree with the views of the writer in Reading Passage 3? Write YES, NO or NOT GIVEN.",
        YNNG)
    mcq_run(qs, 33, "Choose the correct letter, A, B, C or D.", [
        ("According to the article, music stimulates higher brain activity when it", "D", [
            ("A", "provokes hunger."), ("B", "requires thought."), ("C", "is soothing."), ("D", "is pleasing.")]),
        ("According to Dr Schlaug's research, some stroke patients may regain speech if", "A", [
            ("A", "they practise making sounds that are close together."), ("B", "they reactivate the left side of the brain."),
            ("C", "they receive music therapy daily."), ("D", "they listen to tunes in groups.")]),
        ("According to the Cochrane Collaboration review, some research into the link between music and pain relief suggests", "B", [
            ("A", "the value of music is underestimated."), ("B", "the value of music may be limited."),
            ("C", "more studies are needed in these areas."), ("D", "patients welcome this research.")]),
    ])
    endings = lettered("ABCDEFGH", [
        "rely less on drugs.", "get heavier.", "exhibit improved social interaction.", "experience psychological benefits.",
        "sleep more soundly.", "suffer less discomfort.", "accept their situation more easily.", "have stronger resistance to disease."])
    add(qs, 36, [
        "Burn victims who receive music therapy",
        "People with schizophrenia who receive music therapy",
        "Autistic children who receive music therapy",
        "Premature babies who receive music therapy",
        "Hospitalised children who receive music therapy",
    ], "FDCBH", "Complete each sentence with the correct ending, A-H.", endings, "matching")
    return qs


def reading20_notes():
    return {
        "6": """<p><strong>Reasons for:</strong></p>
<ul><li>locks allowed canal boats to operate in regions that had [[6]]</li></ul>
<p><strong>How locks operate:</strong></p>
<ul>
<li>a boat is shut in the [[7]] of the lock</li>
<li>[[8]] open or close to raise or lower the level of the water</li>
<li>water levels have to be [[9]] before the boat can exit</li>
</ul>""",
        "24": """<p>Historical evidence seems to show that humans had common sleep patterns which were quite unlike today's eight hours of unbroken sleep each night. People habitually went to bed early, soon after [[24]], slept for a while, then woke up for a few hours of activity or perhaps to consider, for example, the meaning of their [[25]].</p>
<p>There was little else to do at home in the dark, since what little means of lighting they had, such as using candles, was costly. In 16th-century Europe, people tended to stay at home at night because they feared [[26]] on largely unlit city streets. Once urban street lighting improved, night life in cities became popular, and recreational spots like coffee houses came to be considered fashionable. Consequently sleeping patterns also began to change.</p>""",
    }


# --------------------------------------------------------------------------

def make_exam(number, audio, listening, listening_notes, content, reading, reading_notes,
              task1_image, task1, task2, question_images=None):
    listen = {
        "title": "Listening", "section_type": "listening", "order": 1, "duration_minutes": 40,
        "audio_file": f"../../TESTLAR/14/{audio}", "notes": listening_notes, "content": "",
        "questions": listening,
    }
    if question_images:
        listen["question_images"] = question_images
    return {
        "title": f"IELTS Full Mock Test {number}",
        "description": "To‘liq IELTS Academic mock test: Listening, Reading va Writing.",
        "exam_type": "mock", "price": 0, "duration_minutes": 170, "is_active": True,
        "sections": [
            listen,
            {"title": "Reading", "section_type": "reading", "order": 2, "duration_minutes": 60,
             "notes": reading_notes, "content": content, "questions": reading},
            {"title": "Writing", "section_type": "writing", "order": 3, "duration_minutes": 60,
             "image": f"images/{task1_image}", "content": "", "questions": [
                 question(1, task1, "", kind="writing_task", word_limit=150),
                 question(2, task2, "", kind="writing_task", word_limit=250),
             ]},
        ],
    }


def encode_audio():
    for src, dst in [("TEST 1 (JF).mp3", "listening19.mp3"), ("TEST 2 (JF).mp3", "listening20.mp3")]:
        if not (SOURCE / dst).exists():
            # No system ffmpeg here: fall back to the imageio-ffmpeg binary.
            ffmpeg = shutil.which("ffmpeg")
            if not ffmpeg:
                import imageio_ffmpeg
                ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            subprocess.run([ffmpeg, "-v", "error", "-i", str(SOURCE / src), "-codec:a", "libmp3lame",
                            "-b:a", "128k", str(SOURCE / dst)], check=True)


def main():
    from PIL import Image

    IMAGES.mkdir(parents=True, exist_ok=True)
    # Keep only the charts; the question text shows the task wording.
    Image.open(SOURCE / "photo_2026-12-12_20-29-42.jpg").crop((0, 95, 640, 560)).save(
        IMAGES / "mock_test_19_task1.jpg", quality=95)
    Image.open(SOURCE / "photo_2026-12-12_20-29-33.jpg").crop((0, 205, 512, 415)).save(
        IMAGES / "mock_test_20_task1.jpg", quality=95)
    # The campsite map (Listening Q11-16) is the third picture on page 2 of
    # the TEST 1 booklet (the first two are the page's logo and watermark).
    tmp = IMAGES / "mock_test_19_map_raw"
    subprocess.run(["pdfimages", "-f", "2", "-l", "2", "-png", str(SOURCE / "Test 1 (JF).pdf"), str(tmp)], check=True)
    raw = sorted(IMAGES.glob("mock_test_19_map_raw-*.png"))
    Image.open(raw[-1]).convert("RGB").save(IMAGES / "mock_test_19_campsite_map.jpg", quality=90)
    for path in raw:
        path.unlink()
    encode_audio()

    exam19 = make_exam(
        19, "listening19.mp3", listening19(), listening19_notes(),
        reading19_content(), reading19(), reading19_notes(), "mock_test_19_task1.jpg",
        "The bar chart below shows how households in a European country spent their weekly income in 1990 and in 2020. Summarise the information by selecting and reporting the main features, and make comparisons where relevant.",
        "Some children spend hours every day on their smartphones. Why is this the case? Is this a positive or negative trend?",
        {"11": "images/mock_test_19_campsite_map.jpg"},
    )
    exam20 = make_exam(
        20, "listening20.mp3", listening20(), listening20_notes(),
        reading20_content(), reading20(), reading20_notes(), "mock_test_20_task1.jpg",
        "The pie graphs below show the result of a survey of children's activities. The first graph shows the cultural and leisure activities that boys participate in, whereas the second graph shows the activities in which the girls participate. Summarise the information by selecting and reporting the main features, and make comparisons where relevant.",
        "Some believe that tackling environmental issues should be managed by a global organisation instead of being handled individually by national governments. Do you agree or disagree with this belief?",
    )
    for number, exam in [(19, exam19), (20, exam20)]:
        assert [q["order"] for q in exam["sections"][0]["questions"]] == list(range(1, 41)), number
        assert [q["order"] for q in exam["sections"][1]["questions"]] == list(range(1, 41)), number
        (DATA / f"ielts_full_mock_test_{number}.json").write_text(
            json.dumps(exam, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
