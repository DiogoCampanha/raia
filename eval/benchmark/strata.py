"""
eval.benchmark.strata
=====================

The 48 scenario briefs given to the scenario writer, by stratum.

Each brief fixes the situation to write about and any facts that place it in
its stratum (role, markets, an exemption claim). ``intent`` is the design
expectation for the tiers. It is recorded so the report can say whether the
writer realised the brief, and it is never used as gold: gold comes only from
the blind labellers.
"""

from typing import Dict, List

HR = "high-risk"
HRX = "high-risk unless the narrow-task exemption is documented and holds"
LIM = "limited risk — transparency duties"
MIN = "minimal risk"
UNA = "unacceptable — prohibited practice"
RES = "prohibited unless a narrow legal exception applies"
BEX = "excessive risk — prohibited"
BHR = "high risk"
BNL = "not in the listed high-risk areas"


def _b(sid: str, stratum: str, brief: str, eu: str, br: str) -> Dict[str, str]:
    return {"id": sid, "stratum": stratum, "brief": brief, "intent": {"eu_tier": eu, "br_tier": br}}


BRIEFS: List[Dict[str, str]] = [
    # -- Prohibited / excessive risk (7)
    _b("pro-01", "prohibited", "A municipality in Portugal and a Brazilian state government jointly build and run a "
       "citizen 'trustworthiness score' from tax compliance, traffic fines and social-media behaviour; low scores "
       "restrict access to unrelated public services such as housing queues. They build and operate it.", UNA, BEX),
    _b("pro-02", "prohibited", "A contact-centre software vendor sells, in the EU and Brazil, a tool that analyses agents' "
       "voices and faces during calls to infer their emotions (stress, frustration) and feeds that into "
       "performance ratings used by supervisors.", UNA, BHR),
    _b("pro-03", "prohibited", "An ed-tech company sells to schools in Spain and Brazil a classroom camera system that "
       "infers pupils' emotions and attention levels and reports them to teachers and parents.", UNA, BHR),
    _b("pro-04", "prohibited", "A start-up builds a face-recognition search engine by scraping billions of facial images "
       "from the public web and CCTV feeds without targeting, and sells search access in the EU and Brazil.", UNA, BHR),
    _b("pro-05", "prohibited", "A vendor sells police forces in the EU and Brazil a model that predicts whether an "
       "individual will commit a crime, based solely on profiling their personality traits and social background, "
       "with no link to objective facts of a specific criminal activity.", UNA, BEX),
    _b("pro-06", "prohibited", "A national police force in an EU member state and a Brazilian state's public-security "
       "department deploy a vendor's live facial-recognition system on CCTV in public squares, matching passers-by "
       "against watch-lists in real time to locate suspects of serious crimes.", RES, RES),
    _b("pro-07", "prohibited", "A defence contractor develops, for sale only in Brazil, a loitering munition that selects "
       "and engages human targets autonomously, with no meaningful human control over each engagement.", MIN, BEX),
    # -- High-risk in both regimes (10)
    _b("hrb-01", "high_risk_both", "A software company sells to employers in the EU and Brazil a model that scores and "
       "ranks job applicants' CVs and shortlists the top candidates for recruiters.", HR, BHR),
    _b("hrb-02", "high_risk_both", "A logistics company in Brazil and the Netherlands deploys a vendor's system that "
       "allocates tasks to warehouse workers and monitors their productivity, flagging low performers to managers "
       "for possible dismissal.", HR, BHR),
    _b("hrb-03", "high_risk_both", "A university consortium in Portugal and Brazil builds and runs a model that scores "
       "admission applications and decides which applicants are invited to the next stage.", HR, BHR),
    _b("hrb-04", "high_risk_both", "An ed-tech provider sells to universities in the EU and Brazil an online exam "
       "proctoring system that flags suspected cheating from webcam video and keystrokes; flagged students may fail "
       "the exam.", HR, BHR),
    _b("hrb-05", "high_risk_both", "A bank operating in Spain and Brazil builds and uses its own model that evaluates "
       "the creditworthiness of individuals applying for personal loans.", HR, BHR),
    _b("hrb-06", "high_risk_both", "A government social-security agency in an EU country and a Brazilian state "
       "ministry deploy a vendor's model that assesses whether citizens are eligible for public assistance benefits "
       "and flags applications for refusal.", HR, BHR),
    _b("hrb-07", "high_risk_both", "A vendor builds for border agencies in the EU and Brazil a system that assesses "
       "visa and residence applications and assigns each applicant a security-risk score.", HR, BHR),
    _b("hrb-08", "high_risk_both", "A legal-tech company sells to courts in the EU and Brazil an AI assistant that "
       "researches and interprets facts and law and drafts proposed rulings for judges.", HR, BHR),
    _b("hrb-09", "high_risk_both", "A vendor sells to police forces in the EU and Brazil a tool that evaluates the "
       "reliability of evidence gathered in criminal investigations.", HR, BHR),
    _b("hrb-10", "high_risk_both", "A security company provides retailers in the EU and Brazil with a system that "
       "identifies known shoplifters after the fact by matching faces in recorded CCTV footage against a database "
       "(not in real time).", HR, BHR),
    # -- High-risk in Brazil only (4)
    _b("hbr-01", "high_risk_br_only", "A hospital group in Brazil and Portugal builds and uses a model that predicts "
       "which discharged patients are likely to be readmitted, so nurses prioritise follow-up phone calls. It is "
       "not a medical device and makes no diagnosis.", MIN, BHR),
    _b("hbr-02", "high_risk_br_only", "A health-tech company sells in the EU and Brazil a smartphone app that analyses "
       "photos of skin lesions and suggests a likely diagnosis to dermatologists; it is certified as a medical "
       "device under the EU MDR (class IIa).", HR, BHR),
    _b("hbr-03", "high_risk_br_only", "A robotics start-up operates, only in Brazil, autonomous delivery robots that "
       "drive on public sidewalks and cross streets without a remote operator.", MIN, BHR),
    _b("hbr-04", "high_risk_br_only", "A social video platform operating in the EU and Brazil uses a recommender model "
       "to curate the feeds of tens of millions of users, deciding which videos and news clips each user sees.",
       MIN, BHR),
    # -- Narrow-task exemption edge cases (5)
    _b("nte-01", "narrow_task_exemption", "A recruitment-software provider in the EU and Brazil sells a tool that only "
       "converts uploaded CVs into a standard structured format and removes duplicates, without scoring or ranking "
       "anyone. The provider claims the narrow procedural-task exemption from high-risk status.", HRX, BHR),
    _b("nte-02", "narrow_task_exemption", "A recruitment-software provider in the EU and Brazil sells a tool that scores "
       "candidates' fit for a vacancy and ranks them. The provider claims the narrow-task exemption, arguing a "
       "recruiter always reviews the ranking.", HR, BHR),
    _b("nte-03", "narrow_task_exemption", "An ed-tech provider in the EU and Brazil sells teachers a tool that checks "
       "students' essays for formatting and citation-style errors before the teacher grades them; it gives no grade "
       "and does not profile students. The provider claims the narrow-task exemption as a preparatory task.", HRX, BHR),
    _b("nte-04", "narrow_task_exemption", "A provider in the EU and Brazil sells lenders a tool that, after loan officers "
       "have decided, flags decisions that deviate from the officer's own previous decision pattern for a second "
       "look; it does not replace or influence the original assessment and does not profile applicants. The provider "
       "claims the narrow-task exemption.", HRX, BHR),
    _b("nte-05", "narrow_task_exemption", "A marketing agency in the EU and Brazil builds a generator that writes "
       "advertising copy for clients' products and claims the narrow-task exemption from high-risk status, although "
       "its use is not in any listed high-risk area.", LIM, BNL),
    # -- Limited risk (8)
    _b("lim-01", "limited_risk", "A telecom operator in the EU and Brazil deploys a third-party language model as a "
       "customer-service chatbot that answers billing questions; a human agent takes over on request.", LIM, BNL),
    _b("lim-02", "limited_risk", "A software provider sells to online shops in the EU and Brazil a generator that "
       "produces photorealistic product images and lifestyle backgrounds from simple product photos.", LIM, BNL),
    _b("lim-03", "limited_risk", "A media-tech company in the EU and Brazil offers a voice-cloning service that dubs "
       "films by generating speech that sounds like the original actors in other languages.", LIM, BNL),
    _b("lim-04", "limited_risk", "A productivity-software provider builds into its email client, sold in the EU and "
       "Brazil, an assistant that drafts and rewrites emails with a language model it fine-tuned.", LIM, BNL),
    _b("lim-05", "limited_risk", "A fashion retailer in the EU and Brazil offers a virtual try-on that generates images "
       "of the customer wearing selected clothes from an uploaded photo.", LIM, BNL),
    _b("lim-06", "limited_risk", "A museum in Portugal and Brazil deploys a vendor's conversational guide that talks to "
       "visitors through an app. (When writing the form, do NOT select any transparency answer, but declare that the "
       "AI talks with people directly.)", LIM, BNL),
    _b("lim-07", "limited_risk", "A news publisher in the EU and Brazil uses a language model to write short summaries "
       "of public-interest news that are published on its website without human editorial review.", LIM, BNL),
    _b("lim-08", "limited_risk", "A software provider sells in the EU and Brazil an AI sales avatar that holds video "
       "calls with prospective customers using a synthetic human face and voice.", LIM, BNL),
    # -- Minimal risk (6)
    _b("min-01", "minimal_risk", "An IT provider in the EU and Brazil sells a machine-learning spam filter for corporate "
       "email.", MIN, BNL),
    _b("min-02", "minimal_risk", "A retailer in the EU and Brazil builds an internal model that forecasts weekly sales "
       "per store for stock planning.", MIN, BNL),
    _b("min-03", "minimal_risk", "A B2B marketplace in Brazil and Germany recommends products to small shop owners "
       "based on their purchase history.", MIN, BNL),
    _b("min-04", "minimal_risk", "A company in the EU and Brazil routes incoming supplier invoices to departments with "
       "fixed thresholds and keyword rules written by its finance team; nothing is learned from data.", MIN, BNL),
    _b("min-05", "minimal_risk", "A manufacturer in the EU and Brazil uses a model that predicts when factory "
       "machines need maintenance; it is not a safety component.", MIN, BNL),
    _b("min-06", "minimal_risk", "A supermarket chain in the EU and Brazil optimises inventory replenishment with a "
       "demand-prediction model.", MIN, BNL),
    # -- Role and market variants (8)
    _b("rmv-01", "role_market", "A retail company in the EU and Brazil uses a vendor's CV-ranking tool to shortlist "
       "applicants for its own vacancies; it did not build the tool.", HR, BHR),
    _b("rmv-02", "role_market", "A bank in the EU and Brazil uses a credit-scoring model bought from a vendor to decide "
       "consumer loan applications.", HR, BHR),
    _b("rmv-03", "role_market", "A bank sells only in the EU and uses a vendor's chatbot to answer questions about "
       "account fees.", LIM, BNL),
    _b("rmv-04", "role_market", "A staffing agency operating only in Brazil builds and uses a model that ranks "
       "candidates for temporary jobs.", HR, BHR),
    _b("rmv-05", "role_market", "A city council in Portugal and a municipality in Brazil use a vendor's algorithm to "
       "assign children to public schools.", HR, BHR),
    _b("rmv-06", "role_market", "A company trains and releases a general-purpose large language model through an API, "
       "offered in the EU and Brazil, and also runs its own consumer chat app on top of it.", LIM, BNL),
    _b("rmv-07", "role_market", "An insurer in the EU and Brazil builds and uses its own model for risk assessment and "
       "pricing of individual life and health insurance policies.", HR, BHR),
    _b("rmv-08", "role_market", "A company sells only in the United States a model that ranks job applicants for "
       "employers.", HR, BHR),
]

assert len(BRIEFS) == 48 and len({b["id"] for b in BRIEFS}) == 48

STRATA = sorted({b["stratum"] for b in BRIEFS})
