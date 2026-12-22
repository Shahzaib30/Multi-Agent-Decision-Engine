"""The decisions used for the comparison. Each has enough background to make it specific."""

QUESTIONS: list[tuple[str, str]] = [
    (
        "Should a solo developer build their portfolio backend with FastAPI or Django in 2027?",
        "Goal is to get hired as an AI engineer. Knows Python well, has used FastAPI a little, never used Django.",
    ),
    (
        "Should our 6-person startup split its API monolith into services this year?",
        "Deploys take 40 minutes. Billing causes most rollbacks. About 2,000 requests a minute.",
    ),
    (
        "Should a 25-person company require everyone back in the office three days a week?",
        "Fully remote since 2021. Two teams report slow onboarding of juniors. Lease on a 30-desk office is up for renewal.",
    ),
    (
        "Should we raise the price of our $12/month note-taking app to $18?",
        "9,000 subscribers, 3% monthly churn, no price change in three years, costs up 30%.",
    ),
    (
        "Should a mid-size hospital replace its on-premise patient records system with a cloud vendor now or wait two years?",
        "Current system loses vendor support in 30 months. Two ransomware incidents in the region this year. IT team of 9.",
    ),
    (
        "Should a 12-person software agency stop taking fixed-price projects and bill only by the hour?",
        "Three of the last eight fixed-price projects lost money. Two long-standing clients insist on fixed prices.",
    ),
    (
        "Should a bootstrapped SaaS company with $40,000 monthly revenue raise a seed round?",
        "Growing 6% a month, profitable, two founders. A funded competitor launched last quarter.",
    ),
    (
        "Should our team migrate a 200,000-line JavaScript codebase to TypeScript this year?",
        "Eight engineers. About one production bug a week is a type error. A major redesign is planned for the autumn.",
    ),
    (
        "Should a regional bakery chain with five shops start selling through delivery apps?",
        "The apps take a 25 to 30 percent commission. Gross margin is 55 percent. Morning queues already reach the door at two shops.",
    ),
    (
        "Should a university department replace its written take-home exams with oral exams?",
        "About 180 students a year and 6 teaching staff. Suspected AI-written submissions tripled last year.",
    ),
    (
        "Should a 40-person company move from AWS to its own rented servers?",
        "The AWS bill is $65,000 a month and mostly steady compute. Two engineers have run physical servers before.",
    ),
    (
        "Should we open-source our company's core library?",
        "A developer-tools startup with 15 staff. The library is the main thing that sets the product apart. Customers have asked to self-host.",
    ),
    (
        "Should a city of 300,000 people make its buses free to ride?",
        "Fares cover 18 percent of the operating cost. Ridership is 20 percent below its 2019 level. The city budget is balanced but tight.",
    ),
    (
        "Should a mid-career accountant spend a year retraining as a data analyst?",
        "Age 38, with savings for 14 months. The current job is stable and pays $78,000. Has done some SQL and Excel modelling.",
    ),
    (
        "Should our e-commerce shop offer free returns on every order?",
        "Clothing, with an average order of $70. The return rate is 22 percent now, with customers paying $6 per return. Two larger competitors offer free returns.",
    ),
    (
        "Should a 30-person startup adopt a four-day work week?",
        "Engineering-heavy. Customer support has promised replies within one business day. Three people left for burnout-related reasons this year.",
    ),
    (
        "Should we rewrite our eight-year-old mobile app in a cross-platform framework?",
        "Separate iOS and Android codebases with two developers on each. Features reach Android about six weeks after iOS.",
    ),
    (
        "Should a small nonprofit spend 15 percent of its annual budget on a new donor database?",
        "Annual budget of $1.2 million. Donor records are kept in spreadsheets by three part-time staff. Two large gifts were not acknowledged last year.",
    ),
    (
        "Should a manufacturing plant replace a 20-year-old production line now or keep repairing it for three more years?",
        "Unplanned downtime averages 14 hours a month. A new line costs $4 million and takes 9 months to install. Demand is stable.",
    ),
    (
        "Should our company let employees use public AI chat assistants with customer data?",
        "A 60-person insurance broker handling personal and health data. Staff already paste emails into free chat tools. There is no dedicated security team.",
    ),
    (
        "Should a first-time founder build an in-house sales team or sell through resellers?",
        "Business software priced at about $25,000 a year. Six paying customers so far, all from the founder's own network. Twelve months of cash left.",
    ),
    (
        "Should a high school ban smartphones during the whole school day?",
        "About 1,100 students. Teachers report constant distraction. Parents are split, and some say they need to reach their children.",
    ),
    (
        "Should our 10-person data team replace nightly batch jobs with streaming?",
        "Dashboards are up to 24 hours old. Two business teams have asked for same-hour data. The team has no streaming experience.",
    ),
    (
        "Should a family-owned hotel with 45 rooms join a large international chain as a franchise?",
        "Occupancy is 61 percent against 72 percent for chain hotels nearby. Franchise fees are about 10 percent of room revenue. The family has run it for 40 years.",
    ),
]
