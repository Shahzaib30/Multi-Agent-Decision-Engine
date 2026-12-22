"""The decisions used for the comparison. Each has enough background to make it specific."""

# A second set, written after the first results, to confirm a result on fresh questions
CONFIRMATION: list[tuple[str, str]] = [
    (
        "Should a 15-person design studio move from project-based contracts to monthly retainers?",
        "Revenue swings by 40 percent between quarters. Four clients make up 70 percent of income. Two designers left last year citing unpredictable workloads.",
    ),
    (
        "Should a regional newspaper put all its online articles behind a paywall?",
        "1.2 million monthly visitors, 4,000 digital subscribers at $8 a month. Advertising revenue fell 25 percent in two years. A competing free site covers the same region.",
    ),
    (
        "Should a 50-person software company replace its annual performance reviews with quarterly check-ins?",
        "Managers each spend about three weeks a year on reviews. An engagement survey scored feedback quality at 2.8 out of 5. Pay rises are currently tied to the annual rating.",
    ),
    (
        "Should a small online retailer switch from its own warehouse to a third-party fulfilment service?",
        "About 3,000 orders a month, with peaks of 9,000 in November and December. The warehouse lease ends in eight months. Mispick rate is 2.1 percent.",
    ),
    (
        "Should a dental practice with three dentists open a second location?",
        "The current practice is booked five weeks ahead. One dentist plans to retire in four years. A site is available 20 minutes away in a growing suburb.",
    ),
    (
        "Should our team adopt a monorepo for our 14 services?",
        "Twelve engineers. Shared libraries are copied between repositories and drift apart. Builds are run by three different CI setups.",
    ),
    (
        "Should a public library system stop charging late fees?",
        "Late fees bring in $180,000 a year from a $14 million budget. About 18 percent of cardholders are blocked from borrowing because of unpaid fees.",
    ),
    (
        "Should a mid-size law firm let associates work fully remotely?",
        "Eighty lawyers in two cities. Associate turnover is 22 percent a year. Partners say mentoring happens in the office. The office lease runs for six more years.",
    ),
    (
        "Should a mobile game studio switch its main game from paid downloads to free with in-app purchases?",
        "The game costs $4.99 and sells about 6,000 copies a month, down from 15,000. A team of nine. The game has no multiplayer.",
    ),
    (
        "Should a logistics company replace its diesel delivery vans with electric ones over the next three years?",
        "A fleet of 120 vans averaging 140 km a day. Diesel costs have risen 30 percent in three years. The depot has grid capacity for about 40 chargers.",
    ),
    (
        "Should a SaaS startup offer a permanent free tier?",
        "Currently a 14-day trial with 11 percent converting to paid. Hosting costs about $1.40 per active user a month. Two competitors have free tiers.",
    ),
    (
        "Should a university require all first-year students to live on campus?",
        "About 2,400 first-year students and 1,900 dormitory beds. First-year dropout is 14 percent, and lower among students in dormitories. Local rents rose 20 percent in two years.",
    ),
    (
        "Should a family restaurant close on Mondays and Tuesdays?",
        "Those two days bring 11 percent of weekly revenue. Two cooks have resigned in six months citing hours. Rent is fixed regardless of opening days.",
    ),
    (
        "Should our company build its own customer support chatbot or buy one from a vendor?",
        "About 9,000 support tickets a month, 60 percent of them repeat questions. Three engineers could be spared for a quarter. Vendor quotes are near $60,000 a year.",
    ),
    (
        "Should a city replace street parking on its main shopping street with bike lanes?",
        "The street has 140 parking spaces and about 300 shops. Cycling counts doubled in four years. Shop owners are mostly opposed.",
    ),
    (
        "Should a 200-person company move from a single annual planning cycle to quarterly planning?",
        "Last year 40 percent of the annual plan was abandoned by June. Planning takes six weeks of leadership time. Sales contracts are mostly annual.",
    ),
    (
        "Should a biotech startup license its lead compound to a large pharmaceutical company or run the next trial itself?",
        "Eighteen months of cash. The next trial would cost about $30 million. One licensing offer is on the table with a modest upfront payment and milestones.",
    ),
    (
        "Should a secondary school switch from printed textbooks to tablets for all students?",
        "About 900 students. Textbooks cost roughly $95 per student a year. Around 15 percent of families have no reliable home internet.",
    ),
    (
        "Should a consulting firm publish its prices on its website?",
        "Projects range from $20,000 to $400,000. Most leads come by referral. Sales calls often end when the price is first mentioned.",
    ),
    (
        "Should a hardware startup move manufacturing from a contract factory abroad to a domestic one?",
        "About 20,000 units a year. Shipping takes six weeks and defect rates are 3.5 percent. The domestic quote is 28 percent higher per unit.",
    ),
    (
        "Should an open-source project with one full-time maintainer accept a large corporate sponsor that wants a seat on its steering group?",
        "The sponsor offers funding for two more maintainers. The project has about 400 contributors. Some long-time contributors distrust the company.",
    ),
    (
        "Should a health clinic chain replace phone booking with online-only booking?",
        "Twelve clinics. About 45 percent of bookings are by phone, and a third of patients are over 65. Phone staff cost about $400,000 a year.",
    ),
    (
        "Should a 35-person company give every employee equity instead of annual cash bonuses?",
        "Bonuses average 9 percent of salary. The company is profitable and privately held, with no sale planned. Three senior people left for startups offering equity.",
    ),
    (
        "Should a regional airline drop its two least profitable routes?",
        "The two routes lose about $2.1 million a year combined. They feed around 8 percent of passengers onto profitable routes. A public subsidy for one of them is under review.",
    ),
]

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
