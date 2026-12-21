# Scenario model

How the simulator turns a baseline forecast and a "what-if" into numbers.
Every assumption is listed here so nothing is hidden.

## 1. Drivers

The business is described by three monthly drivers:

| Driver | Meaning | Baseline source |
|---|---|---|
| `customers` | customers served in the month | median forecast of the `customers` column |
| `price` | revenue per customer | median `revenue` forecast / median `customers` forecast |
| `marketing_spend` | marketing cost | flat at the last-12-month average |

## 2. Profit and loss

```
revenue         = customers x price
variable_costs  = customers x variable_cost_per_customer
fixed_costs     = constant per month
profit          = revenue - variable_costs - fixed_costs - marketing_spend
```

**Cost split.** Costs are estimated from history with a straight-line fit:
`costs = fixed + variable_cost_per_customer x customers`.
The user can edit both numbers in the app. The fit quality (R²) is shown.

**Assumption:** the `costs` column in the CSV does not include `marketing_spend`.
Marketing is a separate column and is subtracted separately.

## 3. Price lever

Inputs: `price_change` (e.g. +10% = 0.10), `elasticity` (zero or negative), `start` month.

From the start month onward:

```
new_price     = price x (1 + price_change)
new_customers = customers x (1 + price_change) ^ elasticity
```

This is a constant-elasticity demand curve. Example, +10% price with elasticity -1.2:
customers x 1.10^-1.2 = x 0.892, so about 10.8% fewer customers (not exactly 12%,
because the curve compounds). Revenue changes by 1.10 x 0.892 = x 0.981, about -1.9%.
Profit still rises, because serving fewer customers also cuts variable costs.

**Elasticity is an assumption, not something learned from the data.** Past data
rarely contains enough price changes to estimate it. Guide:

| Elasticity | Meaning |
|---|---|
| -0.5 | customers barely react (essentials, few alternatives) |
| -1.0 | sales fall by the same % that price rises (revenue unchanged) |
| -2 or lower | customers react strongly (many competitors, luxury goods) |

**Simplifications in v0.3:** the demand reaction is immediate (no gradual ramp),
there is no competitor response, and the baseline is the median path with no
uncertainty (Monte Carlo comes in v0.5).

## 4. Headline numbers

- **Revenue and profit:** sum over the forecast horizon, compared with the baseline.
- **Avg customers / month:** mean over the horizon.
- **Extra profit starts:** first month from which cumulative scenario profit minus
  baseline profit stays above zero. "Never" if the scenario ends behind the baseline.

## 5. Known limits

- The baseline forecasts `customers` and `revenue` separately, so the implied price can wobble month to month.
- Cost behaviour is assumed linear in customers.
- Needs the columns `revenue`, `customers`, `costs` (`marketing_spend` optional, treated as 0 if absent).
