# UGC NET PYQ Analytical Dashboard: Paper 1, Yoga (100) and Indian Knowledge System (103)

A Streamlit app for UGC NET practice (the General Paper, Paper 1, and Paper 2 for Yoga and IKS), built for Python 3.14 and Streamlit Community Cloud.

| Page | What it does |
|---|---|
| **Practice** | Syllabus-mapped questions with the macro unit and micro-topic above each one. On submit: the correct answer, a detailed explanation, a highlighted **Trend Insight** box and links to study sources. Take the same quiz as many times as you like. |
| **Review Mistakes** | Only the questions whose latest answer was wrong. Each round asks them once; anything missed comes back next round, reshuffled, until a round is **100%** correct. |
| **Performance Analytics** | Real-time score and accuracy for the current attempt and the whole session; accuracy by syllabus unit and micro-topic, colour-coded (🟢 ≥75%, 🟠 50–74%, 🔴 <50%); and a **Topics to Revise** list of every micro-topic below 75%, each with a *Practise* button. |
| **Question Bank** | Coverage by unit and exam session, plus the data check. |
| **Source Library** | Study texts mapped to syllabus units: your PDFs (readable in the app) and recommended public-domain translations still to add. |

Every answer, in Practice or Review, is logged with its question, macro unit, micro-topic, chosen option and result, and saved to the user's account. The sidebar filters by subject, exam year or session, syllabus unit, micro-topic and question format.

## About the data

**Real papers.** `data/questions/` holds official papers as they were printed, one JSON file per paper. It currently holds:

| Paper | Questions | Answers |
|---|---|---|
| UGC NET (CBSE) January 2017, Yoga Paper II (booklet JA-100-17, English version) | 50 | Worked out from the primary texts and matched against a published solved-papers key. All 50 now match it (Q43 and Q44 were confirmed against the collection's Hindi edition). |
| UGC NET (CBSE) January 2017, Yoga **Paper III** (booklet JA-100-17, English version) | 75 | From the **official question booklet** on ugcnetonline.in. No official key was available, so answers are worked out from the primary texts and marked *unverified*; less certain ones say *provisional*. All 75 questions are in; explanations say where an answer rests on judgement. |
| UGC NET (CBSE) November 2017, Yoga Paper II, **Hindi** | 50 | From a published solved-papers collection (admins only), with six items from the **official booklet** (ugcnetonline.in). Every answer follows the **official CBSE answer key** (uploaded to the Drive notes folder); question numbers follow the booklet. Q13 is in; the key gives marks for every option, and the app scores it that way. |
| UGC NET (CBSE) November 2017, Yoga **Paper III** (booklet N-10017, English version) | 75 | From the **official question booklet** on ugcnetonline.in, with the reading passage. Answers worked out from the primary texts and marked *unverified*. All 75 questions are in. |
| UGC NET (CBSE) July 2018, Yoga Paper II, **Hindi** | 100 | From the same collection (admins only), checked against the **official booklet** (ugcnetonline.in): it fixed the numbering of six items and supplied eight missing ones with its printed Hindi (*unverified*). All 100 questions are in; Q21, Q22, Q50 and Q65 note where the answer depends on the source. |
| UGC NET (NTA) December 2018, Yoga Paper 2, **Hindi** | 100 | Numbered as in **NTA's master question paper** (22 Dec 2018, first shift; prepp.in copy). 80 questions come from the same collection (admins only), with both reading passages; the other 18 are transcribed from the master paper. Every answer follows **NTA's final answer key**, matched by question ID. Q12 and Q26 are in, with both options NTA's key accepts. |
| UGC NET June 2019 (26 June, first shift), Yoga Paper 2, **Hindi** | 100 | The original NTA response sheet, question numbers as printed, both passages kept. Every answer follows **NTA's answer key**, matched to each question by its NTA question ID. Q37, Q48 and Q95 were cancelled by NTA; they are kept, and every option scores, as in the exam. |
| UGC NET (NTA) December 2019, Yoga Paper 2 (6 Dec, first shift), **Hindi** | 100 | A candidate's NTA response sheet, renumbered to **NTA's master question paper** for the shift (prepp.in copy), Q51–150, with NTA question IDs kept; both passages kept. (It was listed as 10 Dec 2019 before; the master paper shows it is the 6 Dec first-shift paper, its questions shuffled on the sheet.) 21 answers match the published solved-papers key and are marked *cross-checked*; the rest are worked out and *unverified*. All 100 questions are in; Q94 and Q119 say how sure the answer is. |
| UGC NET (NTA) June 2020 cycle, Yoga Paper 2 (held 5 Nov 2020, second shift) | 100 | From **NTA's master question paper** (NDLI copy), Q51–150, English version. No answer key was available: answers worked out and marked *unverified*. All 100 questions are in. Where the paper itself is flawed (no option exactly right) or the source behind an answer could not be verified, the explanation says so plainly. Q132 (nut-fat order) and Q146 (asks for two practices, allows one) are flawed in the paper. |
| UGC NET December 2020 & June 2021 cycle (22 Nov 2021, first shift), Yoga Paper 2, **Hindi** | 100 | Numbered as in the **official NTA paper** (NDLI copy in the Drive notes folder), which also supplied 16 questions, with NTA question IDs kept. No key was available, so answers are worked out from the texts and marked *unverified*. All 100 questions are in; Q28 and Q41 are flawed in the paper and their explanations say why. |
| UGC NET (NTA) December 2021 & June 2022 cycle, Yoga Paper 2 (held 9 July 2022, slot 2) | 100 | From **NTA's question paper** (NDLI copy), Q51–150, English version. No answer key was available: answers worked out and marked *unverified*. All 100 questions are in. Where the paper itself is flawed (no option exactly right) or the source behind an answer could not be verified, the explanation says so plainly. |
| UGC NET December 2022 cycle (21 Feb 2023, second shift), Yoga Paper 2 | 100 | A printed NTA response sheet ("2023 old paper yoga.pdf"), Sl. No. 1–100, English version. No key was available, so answers are worked out from the texts and marked *unverified*. |
| UGC NET June 2023 (21 June 2023), Yoga Paper 2 | 100 | A printout of the NTA response sheet, Part B 1–100, English version. Every answer follows **NTA's final answer key** for the shift (question IDs matched). NTA dropped Q45. |
| UGC NET (NTA) December 2023, Yoga Paper 2 (8 Dec, second shift) | 100 | From **NTA's master question paper** (NDLI copy), Q51–150, English version; replaces the 15-question coaching handout, whose Hindi is kept as the Hindi translation of those 15. Answers follow **NTA's final answer key** for the shift (question IDs matched); NTA dropped Q76 and accepted two options for Q70. In Q111 and Q115 the English version prints two identical options, so the Hindi version's codes are used. |
| UGC NET June 2024, Yoga Paper 2, Q51–150 (booklet series Y, English version) | 100 | Worked out from the primary texts. No official key was published: this is the pen-and-paper exam of 18 June 2024 that NTA cancelled, so every answer is marked *unverified*, and explanations say where an answer is provisional or the item is flawed. The session is inferred from the printed combined booklet. |
| UGC NET June 2024 re-exam (4 Sep 2024, second shift), Yoga Paper 2, Q51–150, **Hindi** | 100 | The NTA response sheet, question numbers as printed, both passages kept. Answers follow **NTA's final answer key** for the shift (question IDs matched). All 100 questions are in. NTA dropped Q66 and Q131 (no option gives Gītā 16.21). |
| UGC NET (NTA) December 2024 cycle, Yoga Paper 2 (held 7 Jan 2025, second shift) | 100 | From **NTA's master question paper** (NDLI copy), Q51–150, English version. Answers follow **NTA's final answer key** for the shift (question IDs matched). All 100 questions are in. Q131 (Vasiṣṭha Saṃhitā match) is flawed in the paper, and NTA dropped it. |
| UGC NET June 2025 (27 June, second shift), Yoga Paper 2, Q51–150 | 100 | The official NTA response sheet, question numbers as printed, Hindi or English as on the sheet. Every answer follows **NTA's final answer key** (matched by question ID); where the key accepts two options (Q95, Q115, Q132, Q141), both score as right. |
| UGC NET (NTA) December 2025 cycle, Yoga Paper 2 (held 2 Jan 2026, second shift), Q51–150 | 100 | Transcribed from the page images of **NTA's question paper**, English version, in question-ID order, both passages kept. Every answer follows **NTA's final answer key** for the shift (question IDs matched). All 100 questions are in. |
| UGC NET (NTA) June 2026 cycle, Yoga Paper 2 (held 30 June 2026), Q51–150 | 100 | Transcribed from the page images of **NTA's question paper**, English version, in question-ID order, both passages kept. NTA's final key was not available: answers worked out from the texts and marked *unverified*. Q54, Q70, Q71, Q87, Q104, Q120 and Q141 are marked *provisional*. All 100 questions are in. |
| UGC NET (NTA) December 2026, Yoga Paper 2 (21 Dec 2026, 3–6 PM shift) | 100 | From page images of a candidate's response sheet (a coaching copy with suggested answers marked), Q51–150, English, NTA question IDs kept; no personal details or chosen options are stored. NTA's key was not out yet. Every answer was worked out independently; 91 agree with the marked answers and are *cross-checked*. 9 could not be confirmed from the texts (Q63, Q92, Q93, Q101, Q109, Q117, Q120, Q133, Q144): they follow the marked answer, are *unverified* and say so. Q60 is worded the wrong way round in the paper, and its explanation says so. |

**Paper 1, CBSE 2009–2015**, from the official question booklets on UGC's NET archive (ugcnetonline.in), English; the booklets' options (A)–(D) are numbered (1)–(4). No CBSE key could be reached, so every answer is worked out and marked *unverified*.

| Paper | Questions | Notes |
|---|---|---|
| UGC NET (CBSE) June 2009, Paper I (booklet J-00-09, master copy) | 50 | This paper had 50 questions. The Venn diagram of Q31–32 is described in words and the bar chart of Q33–35 is a table; the booklet's alternative Q31–35 for visually handicapped candidates are left out. Q24 has no correct option (1 January 2001 was a Monday) and Q12 does not match the passage (both explained and flagged); Q8–Q11, Q14, Q16, Q23, Q28, Q36, Q37 and Q48 are also flagged as uncertain. |
| UGC NET (CBSE) December 2009, Paper I (booklet D-00-09, set W) | 60 | The Venn diagram of Q35–36 is a table of counts, the graphs of Q37 are described in words and the line graph of Q38–40 is a table of read-off values; the booklet's alternative Q35–40 for blind students are left out. Q36 says "almost" for "at most" (noted). Q2, Q6, Q12, Q14, Q20, Q24, Q53, Q59 and Q60 are flagged as uncertain. |
| UGC NET (CBSE) June 2010, Paper I (booklet J-00-10, set W) | 60 | The Venn diagram (Q35–36) and population graph (Q37) are described in words and the line chart of Q38–40 is a table of read-off values; the booklet's alternative Q35–40 for blind students are left out. Q39 has no exact option and Q40 and Q60 are loosely worded (all flagged); Q4, Q8, Q17, Q21, Q31, Q32, Q34, Q41, Q49 and Q54 are also flagged as uncertain. |
| UGC NET (CBSE) June 2011, Paper I (set W) | 60 | The Venn diagram of Q47–49 is described in words; the booklet's alternative Q47–52 for visually handicapped candidates are left out. Q4, Q14, Q37, Q38 and Q39 are flagged as uncertain. |
| UGC NET (CBSE) December 2011, Paper I (booklet D-00-11, set W) | 60 | The pie chart of Q23–24 is given as a table; the booklet's alternative Q23–24 for blind students are left out. Q1, Q14, Q15, Q18, Q31, Q38, Q48, Q55 and Q58 are flagged as uncertain. |
| UGC NET (CBSE) June 2012, Paper I (set W) | 60 | The pie chart of Q23–24 is given as a table; the booklet's alternative Q23–24 for blind students are left out. Q13 and Q18 are flawed (no option exactly right) and flagged; Q47 is flagged as uncertain. |
| UGC NET (CBSE) December 2012, Paper I (booklet D-00-12, set W) | 60 | Q12 only reaches an option when worked left to right (flagged); Q48 and Q59 are flagged as uncertain. |
| UGC NET (CBSE) June 2013, Paper I (30 June 2013, booklet W-00) | 60 | Q14, Q23, Q44 and Q49 are flagged as uncertain. |
| UGC NET (CBSE) June 2013, Paper I, re-conducted on 8 September 2013 (booklet W-00) | 60 | Q37 and Q39 (passage items whose options fit loosely) are noted; Q4, Q7 and Q53 are flagged as uncertain. |
| UGC NET (CBSE) December 2013, Paper I (booklet W-00) | 60 | Q25 (no option has *The Resourceful Earth*, 1984, before *Our Common Future*, 1987) and Q41 (a plain count gives 7, not offered) are flagged; Q9 is flagged as uncertain. |
| UGC NET (CBSE) June 2014, Paper I (booklet J-00-14, set W) | 60 | Q17's Venn diagram is described in words. Q29's printed figures do not fit any option (flagged); Q1, Q4 and Q48 are flagged as uncertain. |
| UGC NET (CBSE) December 2014, Paper I (booklet D-00-14, set W) | 60 | Q21's Venn diagram is described in words. |
| UGC NET (CBSE) June 2015, Paper I (booklet J-00-15, series A) | 60 | Q40's comparison sign is garbled in the booklet and read as "≥". |
| UGC NET (CBSE) December 2015, Paper I (booklet D-00-15, series P) | 60 | Q53 (renewable-energy target) is flagged as uncertain. |

**Paper 1** (General Paper on Teaching and Research Aptitude), from the solved papers in K. V. S. Madaan's *NTA UGC NET/SET/JRF Paper 1* (Pearson, 3rd ed., 2019) in your shared Drive folder "My book's". Question numbers follow the book. Every answer was worked out independently and checked against the book's key; they are marked *cross-checked* except where noted.

| Paper | Questions | Notes |
|---|---|---|
| UGC NET (CBSE) July 2016, Paper I | 60 | All 60 match the key. |
| UGC NET (CBSE) January 2017, Paper I | 60 | All 60 match the key. A few typesetting slips in the book (a series term, garbled option or item wording) are corrected and flagged in the explanations. |
| UGC NET (CBSE) November 2017, Paper I | 50 | Q35 is in and scored as the official key scored it: the key cancelled it (no option was correct), so every answer counts. |
| UGC NET (CBSE) July 2018, Paper I | 50 | All 50 match the key. |
| UGC NET (NTA) December 2018, Paper 1, set A | 50 | Q41 (a current-affairs item) is *unverified*. |
| UGC NET (NTA) December 2018, Paper 1, set B | 50 | A second December 2018 shift. Q45 is flawed (−23 does not fit in five-bit two's complement) and is kept with the book's answer and an explanation; in Q29 the book's key accepts an invalid conclusion, so the valid option is used and marked *unverified*. |
| UGC NET (NTA) December 2018, Paper 1, 22 Dec first shift | 50 | From **NTA's master question paper** (prepp.in copy), English; every answer from NTA's final key, matched by question ID. Q34 (no correct option; marks to all) and Q43 (two answers accepted) are included and scored as the key scored them. Not from a book, so Paper 1 subscribers see it. |
| UGC NET (NTA) December 2020 & June 2021 cycle, Paper 1 (22 Nov 2021, first shift) | 50 | From the **official NTA paper** (NDLI copy in the Drive notes folder, the same file as the Yoga paper), English, NTA question IDs kept. Answers worked out and marked *unverified*. All 50 questions are in; where the key accepted more than one option, or the answer rests on judgement, the explanation says so. |
| UGC NET (NTA) December 2021 & June 2022 cycle, Paper 1 (held 9 July 2022, slot 2) | 50 | From **NTA's question paper** (NDLI copy), English. Answers worked out and marked *unverified*. All 50 questions are in. |
| UGC NET December 2022 cycle, Paper 1 (21 Feb 2023, second shift) | 50 | From the same NTA response sheet as the Yoga paper (Sl. No. 101–150, numbered 1–50 here). Answers worked out and marked *unverified*. |
| UGC NET June 2023, Paper 1 (21 June 2023) | 50 | From the same NTA response sheet as the Yoga paper, Part A 1–50. Every answer follows **NTA's final answer key** for the shift (question IDs matched). NTA dropped Q13. |
| UGC NET (NTA) December 2023, Paper 1 (8 Dec, second shift) | 50 | From **NTA's master question paper** (NDLI copy), English. Answers follow **NTA's final answer key** for the Yoga shift (question IDs matched). |
| UGC NET (NTA) June 2024 re-exam, Paper 1 (4 Sep 2024, second shift) | 50 | From **NTA's master question paper** (NDLI copy), English. Answers follow **NTA's final answer key** for the Yoga shift (question IDs matched); NTA dropped Q15. |
| UGC NET (NTA) December 2024 cycle, Paper 1 (held 7 Jan 2025, second shift) | 50 | From **NTA's master question paper** (NDLI copy), English. Answers follow **NTA's final answer key** for the Yoga shift (question IDs matched); NTA dropped Q42. |
| UGC NET (NTA) June 2019, Paper 1 (26 June, first shift) | 50 | From **NTA's master question paper** (NDLI copy in the Drive notes folder), English version, with answers from **NTA's answer key** matched by question ID. |
| UGC NET (NTA) December 2019, Paper 1 (6 Dec, first shift) | 50 | From **NTA's master question paper** (prepp.in copy), English, the same session as the Yoga paper. Answers worked out and marked *unverified*. All 50 questions are in. |
| UGC NET (NTA) June 2020 cycle, Paper 1 (held 5 Nov 2020, second shift) | 50 | From **NTA's master question paper** (NDLI copy), English. Answers worked out and marked *unverified*. All 50 questions are in. |
| UGC NET (NTA) June 2025, Paper 1 (27 June, second shift) | 50 | From the **official NTA response sheet**, with answers from **NTA's final answer key**; NTA dropped Q8 (no option is the right sum), so every option scores on it, and Q48, where the key accepts two options, scores both. Unlike the book papers above, subscribers see these. |
| UGC NET (NTA) December 2025, Paper 1 (2 January 2026, second shift) | 50 | From page images of **NTA's question paper** (the owner's seven-paper practice file), English. Every answer follows **NTA's final answer key** for the Yoga shift, matched by question ID. |
| UGC NET (NTA) June 2026, Paper 1 (30 June 2026) | 50 | From page images of **NTA's question paper** (the same practice file), English. NTA's final key could not be reached, so answers are worked out and marked *unverified*; Q40 and Q41 are provisional. |
| UGC NET (NTA) December 2026, Paper 1 (21 Dec 2026, 3–6 PM shift) | 50 | From page images of the same response sheet as the December 2026 Yoga paper, English, NTA question IDs kept. NTA's key was not out yet. All 50 answers were worked out independently, agree with the marked answers, and are *cross-checked*. |

Paper 1 data-interpretation tables are stored as real tables (the `table` field) and shown above their questions. The June 2024 Paper 1 is not on the site yet.

Each question keeps the booklet's wording, numbering and labels (List I in Roman numerals where the paper uses them, and shared reading passages). Each is mapped to a syllabus unit and micro-topic, and has its own detailed explanation. The explanations are written for this app; none are copied from a guidebook. The feedback shows how the answer was checked: *official key*, *cross-checked* or *unverified*.

**Samples.** The app also ships **4 sample questions** (2 Yoga, 2 IKS; one each of the Match-the-List, Sequence, Multiple-statement and Assertion–Reason formats) in `pyq/data/samples.py`. They are **PYQ-pattern model questions**, written to NTA's formats and checked against the primary texts. They are **not copied from a specific paper**, carry no exam year, and appear under *Undated / PYQ-pattern* in the session filter.

**Trend analysis.** The Trend Insight box has two parts.

- **The frequency line is counted, not written.** It comes from the dated papers loaded, counted per subject. For Yoga these are currently January 2017 (Papers II and III), November 2017 (Papers II and III), July 2018, December 2018, June 2019, December 2019, June 2020 (held Nov 2020), June 2021 (held Nov 2021), June 2022 (held July 2022), December 2022, June 2023, December 2023, June 2024 (the cancelled paper and the September re-exam), December 2024 (held Jan 2025), June 2025 and December 2026; for Paper 1, June 2009, December 2009, June 2010, June 2011, December 2011, June 2012, December 2012, June 2013 (30 June and the 8 September re-conduct), December 2013, June 2014, December 2014, June 2015, December 2015, July 2016 to December 2018 (three December 2018 sets), June 2019, December 2019, June 2020, June 2021 (held Nov 2021), June 2022, December 2022, June 2023, December 2023, June 2024 (the September re-exam), December 2024, June 2025, December 2025 (held January 2026), June 2026 and December 2026.
- **The note is written.** It comes from `data/topics.json`: one note per micro-topic on how it is framed, what the examiner targets, the usual traps and a prep move. It makes no claims like "asked 7 times since 2019".

The Yoga count also takes in December 2025 (held Jan 2026) and June 2026.

As more papers go in, the following update automatically:

- the "Frequency in loaded papers" line in every Trend Insight box
- the year filter
- the unit × session grid

See [`data/questions/README.md`](data/questions/README.md) for the format.

The syllabus unit titles in `pyq/syllabus.py` follow NTA's published syllabi via exam portals. Check them against the official PDFs at ugcnet.nta.ac.in.

## Knowledge Base

`data/knowledge.json` holds key facts for every micro-topic in the loaded papers (154 topics), each with the Source Library texts it comes from. After every answer, right or wrong, the question view shows a **Knowledge Base** box: the topic's key facts, how the topic has been asked (how often, in which sessions, in which formats) and the earlier questions on it with their answers. The **Knowledge Base** page lists the same by syllabus unit, with a button to practise each topic. `tests/test_knowledge.py` fails if a topic in the bank has no facts, or if a fact cites a source that isn't in `sources/catalog.json`.

## Sanskrit Texts

Exam questions quote the texts themselves: a mantra, a sūtra, half a verse. The **Sanskrit Texts** page holds the source texts line by line in Devanagari, each line with the chapter-and-verse number it is cited by, and a search box that finds a quoted line typed in Devanagari or in Roman letters (spaces, punctuation and anusvāra spelling are ignored). There are 42 texts and about 21,100 numbered lines so far: for Unit 1 the Nārada Bhakti Sūtra, Gorakṣa Śataka, Sāṃkhya Kārikā, Yājñavalkya Smṛti (all three adhyāyas), the Mokṣadharma of the Śānti Parva and the Araṇya Kāṇḍa of the Vālmīki Rāmāyaṇa; for Unit 2 the ten principal Upaniṣads, the Bhagavad Gītā and the Laghu Yoga Vāsiṣṭha; for Unit 3 the Śvetāśvatara and twenty Yoga Upaniṣads, including the Yogarāja and Darśana; for Unit 4 the Yoga Sūtra; for Unit 5 the Haṭha Pradīpikā, Gheraṇḍa Saṃhitā and Śiva Saṃhitā. Each Knowledge Base topic that has a text links to it.

Each text is one file, `data/texts/<id>.json`: its title, syllabus unit, the micro-topics it belongs to, its sources (ids from `sources/catalog.json`) and its `lines`, each `{"ref": "1.2", "sa": "योगश्चित्तवृत्तिनिरोधः ॥"}` with an optional `"en"` meaning and `"head"` rubric. The texts come from proofread public e-texts (GRETIL, the Advaita Śāradā project, the sanskrit/raw_etexts collection), not from scanned books, so the spelling can be trusted more than OCR; verse numbers follow those editions and can differ by one or two from a printed book. Signed-in users without the subject see the first ten lines of each text. `tests/test_texts.py` checks that every file loads, refs are unique, well-known verses sit at their usual numbers and the search works in both scripts.

**Lines asked in previous papers are highlighted.** `tools/link_pyq_lines.py` reads every dated paper and writes `data/pyq_lines.json`, which the page uses to mark each line a question was asked from: an orange badge ("Quoted in Jun 2023 Q15") when the question itself quotes the line, a violet one ("Asked in Dec 2018 Q86") when the question's explanation gives the line as the source of the answer, by verse number or by quoting it. A switch shows only those lines, each with the questions asked from it, and each Knowledge Base topic has a button for its text's asked lines. Bare technical terms ("Śāmbhavī mudrā", "Ujjāyī, Śītalī") are not counted as quotes, and where an explanation's verse number belongs to another edition of the Haṭha Pradīpikā, Gheraṇḍa Saṃhitā or a minor Upaniṣad, the matching verse a few numbers away is used. Run `python tools/link_pyq_lines.py` again after adding a paper (`--review` lists every link and why it was made).

## Study Notes

Chapter-length notes, to be read like a book:

- **Unit 1, the darśanas** (Vaiśeṣika, Nyāya, Sāṃkhya), in Hindi, written in our own words from the chapter PDFs in the owner's Drive and checked line by line against the sūtras and kārikās.
- **Unit 5, haṭha texts** (English with Sanskrit), so far the **Yoga Bīja** and the **Gorakṣa Saṃhitā**, written from the owner's handwritten notes on each and checked against the Sanskrit the Sanskrit Texts page carries (the Yogaśikhā Upaniṣad's first chapter, which repeats the Yoga Bīja, and the Gorakṣa Śataka, the first half of the Gorakṣa Saṃhitā), the **Śiva Saṃhitā** (one chapter across its five paṭalas), the **Haṭha Pradīpikā** (one chapter per upadeśa) and the **Gheraṇḍa Saṃhitā** (three chapters: the sevenfold yoga and ṣaṭkarma; āsanas and mudrās; pratyāhāra to samādhi), all three written directly from the Sanskrit texts on the Sanskrit Texts page with their verse numbers. The **Haṭha Ratnāvalī** chapter follows the verse numbers of the Lonavla Yoga Institute's critical edition and translation (2002), and the **Siddha Siddhānta Paddhati** chapter the Sanskrit text in Kalyani Mallik's edition (1954), both written in our own words.
- **Unit 6, Allied Sciences**, in English with Hindi terms, 15 chapters: psychology (nature and methods, behaviourism and learning; consciousness, altered states and sleep; personality; cognition; mental health), human anatomy and physiology (cell, tissues, blood and immunity; bones, joints and muscles; nervous system and senses; endocrine and reproductive; heart and lungs; digestion and excretion), and diet and nutrition (macronutrients; vitamins and minerals; energy, metabolism and the balanced diet; yogic and Āyurvedic diet). They follow the syllabus point by point, with the standard textbooks and the ICMR-NIN guidelines as references (cited, not copied).

Each note is one Markdown file, `data/notes/<id>.md`, with a short header (title, subject, unit, order, topics, sources) between `---` lines. Two markers tie notes to the papers: `[[PYQ: id, id]]` after the point a past question was asked from, shown as a badge naming the paper ("PYQ Jun 2023 Q24"), and `[[LIKELY]]` on points not asked yet that the pattern of questions suggests ("Likely next"). Every one of the 252 Unit 6 past questions is marked in its chapter, so a wrong answer in practice links to the exact section it came from. The notes are read on the site only, with no download, and the app's copy protection covers the page; signed-in users without the subject see the opening section. Knowledge Base topics link to their notes. `tests/test_notes.py` checks the headers, topics, sources and markers, and that every Unit 6 question is marked.

## Accounts, saved progress and subscriptions

Users sign in with Google. Every answer is saved to their account (PostgreSQL, for example Supabase), so progress follows them across refreshes and devices. Each subject unlocks with its own **₹500/month** Razorpay subscription; signed-in users get the 4 sample questions free. Questions transcribed from a published book (the six Paper 1 papers, and the Yoga November 2017, July 2018 and December 2018 papers from a solved-papers collection) are shown only to admins, as is the Source Library. The **Subscription** page handles payments; the **Admin** page lists subscribers.

**To go live, follow [`SETUP.md`](SETUP.md)** (Supabase, Render, Google sign-in, Razorpay). Streamlit Community Cloud's terms don't allow commercial apps, so the paid app runs on Render (`render.yaml`).

## Run it on your computer

```bash
python3.14 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
NETPYQ_DEV_MODE=1 streamlit run streamlit_app.py        # no sign-in, full access, local SQLite file
pytest                                                  # 68 tests: data, filters, tracking, analytics, accounts, payments, app flows
```

## Project layout

```
streamlit_app.py          entry point: page setup, navigation, sidebar
pyq/
  config.py               revision threshold (75%), weak threshold (50%), folders, samples on/off
  syllabus.py             the 10 units of each subject and their labels
  model.py                the Question record and its checks
  bank.py                 loads samples + data/questions/*.json + topic notes; skips and reports bad entries
  filters.py              sidebar filter logic
  tracker.py              attempt log, practice runs, the review loop
  analytics.py            accuracy tables, revision list, frequency counts (pandas)
  library.py              the Source Library catalog
  knowledge.py            the knowledge base: key facts per topic, and how each topic is asked
  texts.py                the Sanskrit texts line by line, the search over them, and the lines asked in papers
  notes.py                the Study Notes: chapter notes in Markdown
  data/samples.py         the 4 sample questions
  access.py               who sees what: free samples, paid subjects, book-sourced questions
  store.py                the database: answers and subscriptions per user (SQLAlchemy)
  payments.py             Razorpay Subscriptions over its REST API
  ui/                     Streamlit pages and widgets (the only package that imports streamlit)
    account.py            Google sign-in gate, per-user session, subscription actions
    plans_page.py         Subscription page;  admin_page.py: subscribers and usage
data/questions/           PYQ files, one JSON file per paper
data/knowledge.json       key facts per micro-topic, with their sources
data/texts/               Sanskrit source texts, one JSON file per text, a numbered line per verse
data/pyq_lines.json       which lines previous-year questions were asked from (tools/link_pyq_lines.py)
data/notes/               Study Notes, one Markdown file per chapter
tools/                    scripts that build practice sets and link papers to texts
data/topics.json          trend notes per micro-topic, used by questions without their own trend_analysis
sources/                  PDFs + catalog.json for the Source Library
tests/                    pytest suite, including end-to-end runs with Streamlit's AppTest
SETUP.md                  step-by-step: accounts and secrets needed to go live
render.yaml               Render hosting blueprint
```

## Source Library

`sources/catalog.json` lists study texts per syllabus unit. It currently holds:

- **5 PDFs in the repository**:
  - the official UGC NET Yoga syllabus (code 100)
  - the official UGC NET General Paper (Paper 1) syllabus
  - an open-access (CC BY) paper on yoga trial trends
  - your Ashtakavarga chapter draft
  - a saved ChatGPT conversation, labelled as notes, not a source
- **8 entries for files in your Google Drive "notes UGC" folder** that are too large or not free to publish: Rama Prasad's *Yoga Sutras* with Vyāsa and Vācaspati (1912), the two Hindi *108 Upaniṣad* volumes, the *Mālinīvijayottara Tantra*, and your therapy, Kaivalya Pāda and February 2023 PYQ notes
- **2 Paper 1 books** in the shared folder "My book's": Madaan's *NTA UGC NET/SET/JRF Paper 1* (Pearson, 2019), which supplied the Paper 1 papers, and a Hindi Paper 1 reference book
- **37 entries for the shared Google Drive folder "My book's"**, catalogued unit by unit with their exact file names. Examples:
  - Unit 1: Nārada Bhakti Sūtra, Sāṃkhya Kārikā with Gauḍapāda, Yājñavalkya Smṛti
  - Units 2–3: Gita Press *ईशादि नौ उपनिषद्* and Gītā, the five-Upaniṣad Hindi compilation, verse notes
  - Unit 4: the UPRTOU and UOU Yoga Sūtra course books
  - Unit 5: Kaivalyadhama's *Vasiṣṭha Saṃhitā* and *Haṭha Pradīpikā*, Mallik's *Siddha-Siddhānta-Paddhati*, *Haṭharatnāvalī*
  - Units 6–8: psychology, anatomy and disease-wise therapy notes
  - Unit 9: Gharote and Ganguly's *Teaching Methods for Yogic Practices*
  - Unit 10: five of the six "contemporary practices" the syllabus names (Sūkṣma Vyāyāma, Cyclic Meditation, MSRT, Yoga Nidra, Savitā dhyāna; not Transcendental Meditation)
- **33 recommended texts** still to add. All are public domain, except the Ayush *Common Yoga Protocol* (free from the official site, so link to it rather than redistributing) and Datta & Singh (public domain in India). Examples:
  - Woods's *Yoga-System of Patañjali* (1914, with Vyāsa's commentary)
  - Pancham Sinh's *Haṭha Pradīpikā* (1914)
  - Vasu's *Gheraṇḍa Saṃhitā* (1895)
  - Clark's *Āryabhaṭīya* (1930)
  - Colebrooke's Līlāvatī and Brahmagupta (1817)
  - Ray's *History of Hindu Chemistry*
  - Bhishagratna's *Suśruta Saṃhitā*

To add one, put the PDF in `sources/` and set `file` on its catalog entry. See [`sources/README.md`](sources/README.md). Only add texts you are free to share.
