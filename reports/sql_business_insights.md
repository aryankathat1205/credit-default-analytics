# SQL Business Insights

Source of measurements: **MySQL credit_risk_db.credit_clients**. All values below came from executing `sql/analysis.sql`.

1. **Overall default:** 6,636 of 30,000 customers defaulted, a rate of 22.12%.
2. **Overdue history:** 10,069 customers had at least one positive repayment status; their default rate was 42.73%, versus 11.71% among 19,931 without one. The difference is 31.02 percentage points.
3. **Credit limit bands:** The highest observed default rate was 36.07% in `under_50k` (4,311 customers). The lowest was 11.21% in `500k_plus` (928 customers).
4. **Age groups:** The highest observed rate was 27.19% for `under_25` (2,685 customers); the lowest was 20.30% for `25_34` (13,011 customers).
5. **Payments and outcomes:** Defaulted customers had an average monthly payment of 3,328.22 NTD across the six recorded months, compared with 5,828.24 NTD for non-defaulted customers. Average monthly bills were 43,470.49 and 45,404.82 NTD, respectively.
6. **Monthly overdue share:** 10.26% of customer-month records had a positive repayment status in April 2005, compared with 22.73% in September 2005. These are monthly cross-sections of the same 30,000 customers.

## Limitations

- This is an observational dataset of credit card clients in Taiwan in 2005; the results are not representative of current populations or other markets.
- The target is next-month default, and the six repayment-status columns cover April–September 2005. Associations do not establish causation or justify individual lending decisions.
- Demographic group comparisons can reflect confounding and unequal group sizes. Small category codes and undocumented values should not be given invented meanings.
- Age and credit limit bands are analyst-defined. Changing boundaries can change segment rates.
