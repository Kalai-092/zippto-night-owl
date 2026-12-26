# M7 – AI Judgment and Responsible Decision-Making

## 1. Where AI Can Help

AI can support the Zippto Night Owl analysis by:
- Assisting with SQL query generation and Python data-cleaning workflows.
- Identifying patterns in night and day order behaviour.
- Summarising city-level profitability and experiment results.
- Helping explain statistical outputs and identify areas requiring further investigation.
- Supporting dashboard development and business reporting.

AI can improve analytical productivity, but its outputs must be validated against the actual dataset.

## 2. Where Human Judgment Is Necessary

Human review is essential for:
- Validating data quality, duplicate removal, timestamp conversion and business definitions.
- Confirming financial assumptions, including gross margin, rider costs and store-night fixed costs.
- Interpreting statistical significance and practical business impact.
- Evaluating operational constraints before changing night-store availability.
- Approving pricing, discounts and customer-facing decisions.

AI should not independently approve a city expansion or promotional campaign.

## 3. Responsible Use and Limitations

- Customer-level information must not be exposed in public dashboards or repositories.
- Aggregated datasets should be used for public reporting.
- AI-generated code and conclusions must be checked against reproducible SQL and Python results.
- Correlation or statistical significance alone does not prove causation.
- The experiment has a signup-tenure imbalance, which requires caution when interpreting causal effects.
- Financial recommendations depend on the supplied cost assumptions and should be revisited when actual operating costs change.

## 4. Business Decision

The analysis shows that late-night orders have negative overall contribution after allocating store-night fixed costs. Although free delivery increased night orders per assigned user by 14.85%, contribution per assigned user decreased by approximately ₹12.48.

Therefore, AI-assisted analysis can identify opportunities and support decision-making, but the business decision should remain with human stakeholders.

**Final judgment:** Do not introduce blanket free delivery or expand late-night operations based only on order growth. Prioritise city-level cost optimisation and controlled experiments, with profitability and customer impact reviewed by human decision-makers.