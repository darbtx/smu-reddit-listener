"""Proposed digital-marketing taxonomy.

This module defines the vocabulary consumed by the future matching and dossier
layers. It deliberately does not execute pattern matching yet.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Pattern:
    name: str
    title: str
    description: str
    signals: tuple[str, ...]


@dataclass(frozen=True)
class TaxonomySection:
    name: str
    title: str
    purpose: str
    patterns: tuple[Pattern, ...]


def pattern(name: str, title: str, description: str, *signals: str) -> Pattern:
    return Pattern(name=name, title=title, description=description, signals=signals)


TAXONOMY = (
    TaxonomySection(
        name="market_and_customer",
        title="Market and customer acquisition problems",
        purpose="How marketers find, persuade, convert, and retain viable customers.",
        patterns=(
            pattern("rising_cac", "Rising acquisition cost", "Customer acquisition is becoming more expensive.", "CAC", "cost per acquisition", "too expensive to acquire"),
            pattern("lead_quality", "Poor lead quality", "Volume exists but prospects are weak, irrelevant, or unqualified.", "bad leads", "lead quality", "unqualified leads"),
            pattern("demand_generation", "Insufficient demand", "Difficulty creating awareness or demand rather than harvesting existing intent.", "no demand", "generate demand", "create demand", "nobody knows us"),
            pattern("conversion_friction", "Conversion friction", "Traffic or attention fails to convert into action.", "not converting", "conversion rate", "traffic but no sales"),
            pattern("retention_and_ltv", "Retention and lifetime value", "Churn, weak repeat purchase, or low customer value undermines acquisition.", "churn", "retention", "lifetime value", "LTV"),
            pattern("market_saturation", "Market saturation", "Crowded categories make attention and differentiation difficult.", "saturated", "crowded market", "commoditized"),
            pattern("trust_and_credibility", "Trust and credibility", "Prospects hesitate because claims, proof, or authority are weak.", "trust", "credibility", "social proof", "case study"),
        ),
    ),
    TaxonomySection(
        name="measurement_and_attribution",
        title="Measurement, attribution, and data problems",
        purpose="Whether practitioners can observe outcomes and make defensible decisions.",
        patterns=(
            pattern("attribution_ambiguity", "Attribution ambiguity", "Teams cannot determine which touchpoint or channel caused an outcome.", "attribution", "which channel", "credit for conversion"),
            pattern("tracking_breakage", "Tracking breakage", "Tags, pixels, events, or platform reporting are incomplete or unreliable.", "tracking broken", "pixel", "conversion tracking", "tag manager"),
            pattern("privacy_signal_loss", "Privacy-driven signal loss", "Consent, cookie, device, or regulatory changes reduce observability.", "cookie", "consent mode", "iOS", "privacy"),
            pattern("ga4_analytics_friction", "Analytics and GA4 friction", "Analytics tools are difficult to configure, interpret, or trust.", "GA4", "analytics", "data discrepancy"),
            pattern("incrementality", "Incrementality uncertainty", "Reported conversions may not represent causal lift.", "incrementality", "would have converted", "holdout", "lift test"),
            pattern("offline_and_crm_gap", "Offline and CRM data gaps", "Sales, CRM, call, or offline outcomes do not connect cleanly to marketing.", "offline conversion", "CRM", "closed-loop", "call tracking"),
            pattern("vanity_metrics", "Vanity metrics and KPI mismatch", "Visible engagement metrics are disconnected from business value.", "vanity metric", "followers", "impressions", "KPI"),
            pattern("reporting_pressure", "Reporting and ROI pressure", "Stakeholders demand certainty or short-term ROI the data cannot support.", "prove ROI", "reporting pressure", "demands ROI", "wants ROI", "weekly ROI", "justify spend", "explain incrementality to leadership"),
        ),
    ),
    TaxonomySection(
        name="paid_media",
        title="Paid media problems and tactics",
        purpose="Search, social, display, retail-media, and other paid acquisition concerns.",
        patterns=(
            pattern("cpc_cpm_inflation", "CPC and CPM inflation", "Auction prices are rising or reach is becoming less efficient.", "CPC", "CPM", "costs increased", "expensive clicks"),
            pattern("platform_automation_loss_of_control", "Automation and loss of control", "Automated campaigns obscure decisions or remove useful controls.", "Performance Max", "PMax", "Advantage+", "black box"),
            pattern("creative_fatigue", "Creative fatigue", "Ad performance decays as audiences tire of repeated creative.", "creative fatigue", "ad fatigue", "frequency"),
            pattern("audience_targeting_degradation", "Targeting degradation", "Audience targeting is less precise or less available.", "targeting", "lookalike", "broad match", "audience signal"),
            pattern("click_fraud_and_junk_traffic", "Fraud and junk traffic", "Paid traffic contains bots, accidental clicks, spam, or low-quality placements.", "click fraud", "bot traffic", "junk leads", "spam leads", "form fills look like spam"),
            pattern("campaign_volatility", "Campaign volatility", "Results change abruptly after edits, learning resets, or platform changes.", "learning phase", "performance dropped", "campaign volatility"),
            pattern("paid_media_tactic", "Emerging paid-media tactic", "A proposed new campaign, bidding, creative, or media-buying practice.", "tested", "campaign structure", "bidding strategy", "creative testing"),
        ),
    ),
    TaxonomySection(
        name="seo_and_search",
        title="SEO and search problems and tactics",
        purpose="Organic discovery across traditional and AI-mediated search.",
        patterns=(
            pattern("ranking_volatility", "Ranking and algorithm volatility", "Organic visibility changes unpredictably after updates.", "ranking dropped", "algorithm update", "core update"),
            pattern("zero_click_search", "Zero-click search", "Search platforms answer directly and reduce site visits.", "zero click", "no click", "AI Overview"),
            pattern("ai_search_visibility", "AI-search visibility", "Brands or content fail to appear in generated answers or citations.", "ChatGPT", "Perplexity", "AI visibility", "cited by AI"),
            pattern("indexing_and_crawl", "Indexing and crawl problems", "Search engines cannot reliably discover, render, or index content.", "not indexed", "crawl", "robots.txt", "Search Console"),
            pattern("authority_and_links", "Authority and link acquisition", "Teams struggle to earn credible mentions, links, or topical authority.", "backlinks", "domain authority", "topical authority"),
            pattern("local_search", "Local search", "Local rankings, profiles, reviews, and map visibility create distinct problems.", "local SEO", "Google Business Profile", "map pack"),
            pattern("search_tactic", "Emerging search tactic", "A proposed new SEO, GEO, AEO, or search-discovery practice.", "GEO", "AEO", "schema", "query fan-out"),
            pattern("seo_no_longer_working", "SEO tactic no longer working", "A formerly accepted organic-search practice is reported ineffective.", "doesn't work anymore", "SEO is dead", "stopped working"),
        ),
    ),
    TaxonomySection(
        name="social_and_community",
        title="Social media and community problems and tactics",
        purpose="Organic social distribution, community participation, creators, and platform dynamics.",
        patterns=(
            pattern("organic_reach_decline", "Organic reach decline", "Unpaid posts reach fewer relevant people.", "reach dropped", "organic reach", "algorithm killed"),
            pattern("algorithm_volatility", "Social algorithm volatility", "Feed and recommendation changes destabilize performance.", "algorithm change", "feed", "recommendation"),
            pattern("engagement_quality", "Low-quality engagement", "Visible engagement does not create meaningful attention or outcomes.", "engagement", "empty followers", "bots"),
            pattern("platform_fragmentation", "Platform fragmentation", "Teams struggle to choose or maintain many social platforms.", "which platform", "too many platforms", "fragmented audience"),
            pattern("community_management", "Community management", "Moderation, response workload, and genuine participation are difficult.", "community management", "moderation", "respond to comments"),
            pattern("creator_influencer", "Creator and influencer marketing", "Creator selection, pricing, authenticity, and measurement create uncertainty.", "influencer", "creator", "UGC"),
            pattern("social_tactic", "Emerging social tactic", "A proposed new organic-social, creator, or community practice.", "content series", "social listening", "employee advocacy"),
        ),
    ),
    TaxonomySection(
        name="content_and_brand",
        title="Content and brand problems and tactics",
        purpose="Creation, differentiation, distribution, and performance of brand communications.",
        patterns=(
            pattern("content_saturation", "Content saturation", "Too much similar content makes attention and differentiation harder.", "content saturation", "content overload", "everyone is posting"),
            pattern("generic_ai_content", "Generic AI-generated content", "Automation creates undifferentiated, inaccurate, or low-value material.", "AI slop", "generic content", "sounded generic", "AI-generated"),
            pattern("production_bottleneck", "Content production bottleneck", "Teams lack time, skills, approvals, or throughput.", "content calendar", "can't keep up", "approval bottleneck", "overwhelmed making", "small team"),
            pattern("distribution_gap", "Content distribution gap", "Content is produced but does not reach an audience.", "no distribution", "distribution is missing", "distribution was still missing", "nobody sees", "content promotion"),
            pattern("brand_differentiation", "Weak differentiation", "Messaging fails to communicate a distinct, credible reason to choose the brand.", "differentiate", "positioning", "sounds the same", "USP"),
            pattern("messaging_inconsistency", "Messaging inconsistency", "Channels, pages, or teams describe the offer differently.", "inconsistent messaging", "mixed signals", "different story", "different message"),
            pattern("authenticity_and_voice", "Authenticity and voice", "Audiences resist content that feels artificial, promotional, or impersonal.", "authentic", "human voice", "sounds robotic"),
            pattern("content_tactic", "Emerging content tactic", "A proposed new format, workflow, repurposing, or distribution practice.", "repurpose", "short-form", "newsletter", "video"),
        ),
    ),
    TaxonomySection(
        name="owned_channels_and_conversion",
        title="Email, lifecycle, website, and conversion problems",
        purpose="Owned-channel execution from audience capture through nurture, site experience, and purchase.",
        patterns=(
            pattern("email_deliverability", "Email deliverability", "Messages are filtered, blocked, or fail to reach the inbox.", "deliverability", "spam folder", "domain reputation"),
            pattern("list_growth_and_quality", "List growth and quality", "Teams struggle to build a permissioned, engaged audience.", "email list", "subscribers", "opt-in", "list quality"),
            pattern("lifecycle_automation", "Lifecycle automation", "Nurture, onboarding, retention, and reactivation flows are incomplete or ineffective.", "drip campaign", "welcome flow", "nurture", "reactivation"),
            pattern("personalization_and_segmentation", "Personalization and segmentation", "Targeting messages by need or behavior is difficult, intrusive, or unproductive.", "segmentation", "personalization", "dynamic content"),
            pattern("landing_page_and_cro", "Landing pages and CRO", "Landing-page structure, testing, or message match limits conversion.", "landing page", "CRO", "A/B test", "conversion optimization"),
            pattern("website_ux_and_performance", "Website UX and performance", "Usability, accessibility, speed, or mobile experience obstructs marketing outcomes.", "site speed", "Core Web Vitals", "mobile UX", "bounce rate"),
            pattern("checkout_and_commerce_friction", "Checkout and commerce friction", "Catalog, feed, cart, checkout, or marketplace problems interrupt purchase.", "checkout", "abandoned cart", "product feed", "Merchant Center"),
            pattern("owned_channel_tactic", "Emerging owned-channel tactic", "A proposed new email, lifecycle, website, or conversion practice.", "interactive quiz", "progressive profiling", "email automation", "CRO test"),
        ),
    ),
    TaxonomySection(
        name="ai_and_automation",
        title="AI-related disruption and automation",
        purpose="How generative AI changes workflows, channels, economics, quality, and skills.",
        patterns=(
            pattern("ai_workflow_automation", "AI workflow automation", "AI reduces manual work or changes how marketing work is performed.", "automate", "agent", "workflow", "copilot"),
            pattern("ai_quality_risk", "AI quality and hallucination risk", "Generated output is wrong, bland, unsafe, or difficult to trust.", "hallucination", "fact check", "quality control"),
            pattern("ai_job_and_skill_disruption", "Job and skill disruption", "Practitioners worry about role displacement or changing skill requirements.", "replace marketers", "job", "upskill", "career"),
            pattern("ai_tool_sprawl", "AI tool proliferation", "Rapidly multiplying AI tools create evaluation and integration problems.", "AI tools", "tool fatigue", "another AI tool"),
            pattern("ai_governance", "AI governance and rights", "Copyright, disclosure, privacy, policy, and brand-safety questions emerge.", "copyright", "disclosure", "AI policy", "brand safety"),
            pattern("ai_economic_pressure", "AI-driven economic pressure", "Automation changes pricing, staffing, volume, or client expectations.", "charge less", "faster with AI", "commoditized"),
            pattern("ai_opportunity", "AI opportunity", "Practitioners report promising new capabilities, workflows, or advantages.", "game changer", "saved hours", "excited about AI"),
        ),
    ),
    TaxonomySection(
        name="strategy_and_market_change",
        title="Strategy, channel mix, and external change",
        purpose="Cross-channel decisions and market forces that do not belong to one execution channel.",
        patterns=(
            pattern("channel_dependency", "Platform and channel dependency", "A business is dangerously dependent on one intermediary or traffic source.", "dependent on", "all our traffic", "platform risk"),
            pattern("channel_mix", "Channel-mix uncertainty", "Teams cannot decide how to allocate effort and budget across channels.", "channel mix", "where to spend", "which channel"),
            pattern("brand_vs_performance", "Brand versus performance tension", "Short-term measurable demand capture conflicts with long-term brand investment.", "brand marketing", "performance marketing", "upper funnel"),
            pattern("marketing_short_termism", "Marketing short-termism", "Pressure for immediate results prevents learning or durable capability building.", "quick win", "immediate ROI", "overnight results"),
            pattern("customer_behavior_shift", "Changing customer behavior", "Discovery, evaluation, trust, or buying behavior is moving to new places or formats.", "buyer behavior", "search behavior", "discovery", "dark social"),
            pattern("economic_demand_pressure", "Economic and demand pressure", "Macroeconomic or category conditions reduce demand or increase scrutiny.", "recession", "downturn", "demand is down", "economic uncertainty"),
            pattern("privacy_regulation_and_compliance", "Privacy, regulation, and compliance", "Rules or platform policies constrain targeting, content, consent, or data use.", "GDPR", "CCPA", "compliance", "privacy policy"),
            pattern("strategic_prioritization", "Strategic prioritization", "Teams confuse activity with strategy or cannot choose what not to do.", "marketing strategy", "prioritize", "too many initiatives", "focus"),
        ),
    ),
    TaxonomySection(
        name="resources_tools_and_operations",
        title="Resources, tools, agencies, and organizational problems",
        purpose="Constraints and handoffs surrounding the marketing work itself.",
        patterns=(
            pattern("budget_constraint", "Budget constraint", "Available spend is too small, uncertain, or under pressure.", "small budget", "budget cut", "can't afford", "cannot afford"),
            pattern("time_and_bandwidth", "Time and bandwidth", "Teams lack capacity to execute or learn effectively.", "no time", "bandwidth", "overwhelmed"),
            pattern("skills_gap", "Skills gap", "Required capabilities are missing or difficult to hire.", "skills gap", "hire", "don't know how"),
            pattern("tool_cost_and_sprawl", "Tool cost and sprawl", "Too many costly tools create complexity and duplicated functionality.", "tool stack", "subscription", "too many tools"),
            pattern("tool_love", "Tools practitioners love", "A tool receives specific, experience-based praise.", "recommend", "worth it", "love this tool"),
            pattern("tool_hate", "Tools practitioners dislike", "A tool receives specific criticism for cost, usability, accuracy, or lock-in.", "hate", "overpriced", "cancelled", "not worth it"),
            pattern("agency_client_expectations", "Agency/client expectation mismatch", "Goals, timelines, or definitions of success conflict.", "client expects", "unrealistic expectations", "agency promised", "client brief keeps changing", "stakeholder wants"),
            pattern("agency_scope_and_pricing", "Agency scope and pricing", "Scope creep, retainers, pricing, and commoditization cause friction.", "scope creep", "retainer", "pricing", "charge clients"),
            pattern("agency_trust_and_reporting", "Agency trust and reporting", "Clients or agencies dispute transparency, reporting, competence, or value.", "agency report", "unclear reporting", "polished reporting", "reporting transparency", "trust", "scam", "fired agency"),
            pattern("sales_marketing_alignment", "Sales/marketing alignment", "Definitions, feedback, ownership, and incentives conflict across functions.", "sales and marketing", "MQL", "SQL", "handoff"),
            pattern("organizational_silos", "Organizational silos", "Teams, regions, or channels operate without coordination.", "silo", "different teams", "cross-functional"),
            pattern("leadership_buy_in", "Leadership buy-in", "Executives misunderstand, deprioritize, or repeatedly redirect marketing.", "leadership", "CEO", "buy-in", "stakeholder"),
        ),
    ),
)


STANCE_PATTERNS = (
    pattern("frustration", "Frustration", "Explicit annoyance, exhaustion, disappointment, or confusion.", "frustrated", "fed up", "struggling", "confused"),
    pattern("question", "Question or request for help", "The author seeks explanation, advice, comparison, or troubleshooting.", "how do", "what should", "any advice", "why is"),
    pattern("no_longer_working", "No longer working", "A tactic or channel is described as having lost effectiveness.", "no longer works", "stopped working", "used to work", "dead"),
    pattern("emerging_tactic", "Emerging tactic", "A new or newly important practice is being tested or recommended.", "testing", "started using", "new tactic", "experiment"),
    pattern("worried", "Worried or threatened", "The author anticipates a negative future change.", "worried", "concerned", "afraid", "threat"),
    pattern("excited", "Excited or optimistic", "The author anticipates opportunity or reports promising change.", "excited", "optimistic", "promising", "opportunity"),
    pattern("contrarian", "Contrarian or dissenting", "The item explicitly challenges a prevailing claim or tactic.", "unpopular opinion", "disagree", "overhyped", "actually"),
    pattern("reported_outcome", "Reported outcome", "The item claims a measured result, failure, or before/after change.", "increased", "decreased", "went from", "%", "$"),
)


EVIDENCE_TYPES = (
    "problem_statement",
    "question",
    "tactic_or_workaround",
    "reported_outcome",
    "tool_evaluation",
    "prediction",
    "objection_or_dissent",
)


PROBLEM_SOLUTION_ROLES = (
    "problem",
    "frustration",
    "question_about_problem",
    "attempted_solution",
    "recommended_solution",
    "solution_reported_successful",
    "solution_reported_unsuccessful",
    "solution_tradeoff_or_warning",
    "unclear",
)


WORK_CONTEXTS = (
    "agency",
    "in_house_practitioner",
    "small_business_owner",
    "entrepreneur_or_founder",
    "student_or_beginner",
    "unknown",
)


def all_patterns() -> tuple[Pattern, ...]:
    return tuple(pattern_item for section in TAXONOMY for pattern_item in section.patterns) + STANCE_PATTERNS
