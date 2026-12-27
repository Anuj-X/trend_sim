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

Ideas (levers) change these drivers. The new-product lever adds extra columns
(`product_revenue`, `product_costs`, `extra_fixed_costs`, `one_off_costs`).

## 2. Profit and loss

```
core_revenue    = customers x price
revenue         = core_revenue + product_revenue
variable_costs  = customers x variable_cost_per_customer + product_costs
fixed_costs     = fixed_cost + extra_fixed_costs
profit          = revenue - variable_costs - fixed_costs - marketing_spend - one_off_costs
```

**Cost split.** Costs are estimated from history with a straight-line fit:
`costs = fixed + variable_cost_per_customer x customers`.
The user can edit both numbers in the app. The fit quality (R²) is shown.

**Assumption:** the `costs` column in the CSV does not include `marketing_spend`.
Marketing is a separate column and is subtracted separately.

## 3. Ramp-up (shared by the marketing and product levers)

New ideas do not deliver instantly. A ramp turns "starts in month `s`, full effect after `R` months" into a multiplier per month:

```
ramp(t) = 0                          for t < s
ramp(t) = min(1, (t - s + 1) / R)    for t >= s
```
With `R = 1` the effect is immediate. Example: start 3, R = 4 gives 0, 0, 0, 0.25, 0.5, 0.75, 1, 1, ...
Costs that are paid up front (extra marketing spend, launch cost) are not delayed. Only the benefit is.

## 4. Price lever

Inputs: `price_change` (+10% = 0.10), `elasticity` (zero or negative), `start` month.

From the start month onward:

```
new_price     = price x (1 + price_change)
new_customers = customers x (1 + price_change) ^ elasticity
```

Constant-elasticity demand. Example: +10% with elasticity -1.2 gives customers x 1.10^-1.2 = x 0.892
(10.8% fewer, not exactly 12%, because the curve compounds). Revenue changes by about -1.9%,
yet profit rises because serving fewer customers also cuts variable costs.

**Elasticity is an assumption, not something learned from the data.** Past data rarely contains
enough price changes to estimate it.

| Elasticity | Meaning |
|---|---|
| -0.5 | customers barely react (essentials, few alternatives) |
| -1.0 | sales fall by the same % that price rises (revenue unchanged) |
| -2 or lower | customers react strongly (many competitors, luxury goods) |

## 5. Marketing lever

Inputs: `extra_spend` per month, `cost_per_customer`, `start`, `ramp_months`, `half_efficiency_spend`.

```
extra marketing spend (each month from start) = extra_spend             (paid immediately)
extra customers per month = ramp(t) x (extra_spend / cost_per_customer) / (1 + extra_spend / half_efficiency_spend)
```

- **Cost per new customer** is what the first small bit of extra spend costs per customer won.
- **Diminishing returns:** the factor `1 / (1 + extra_spend / half_efficiency_spend)` is 1 for tiny spend and
  0.5 when extra spend equals `half_efficiency_spend` (default: the baseline monthly marketing spend, so
  doubling your budget makes each unit half as effective). Extra customers are therefore capped at
  `half_efficiency_spend / cost_per_customer` per month, however much is spent.
- Extra customers pay the scenario's price and add variable cost like any other customer.

**Where the default cost per customer comes from.** The app suggests
`last-12-month marketing spend / customers served`. This is an **optimistic starting point, not a measurement**:
it treats every customer as won by marketing, and it is an average, while the next customer costs more.
On the sample data it is 5.41, which makes marketing look about 3.8x profitable; at 20 it is roughly break-even
and at 40 it loses money. Learning it by regression was rejected: with 1 to 3 years of monthly data the
relationship between spend and customers is too noisy (R² = 0.00 on the sample data).
To keep the assumption visible, the app shows "profit added per 1.00 of extra marketing" next to the inputs.

## 6. New-product lever

Inputs: `mature_revenue` per month, `margin`, `launch_cost`, `running_cost`, `ramp_months`, `start`.

```
product_revenue(t)  = mature_revenue x ramp(t)
product_costs(t)    = product_revenue(t) x (1 - margin)       (counted with variable costs)
extra_fixed_costs   = running_cost per month from the launch month
one_off_costs       = launch_cost, in the launch month only
```
The product adds its own revenue and does not take customers from the core business or share its price.
Because there is an upfront cost to recover, the "extra profit starts" number becomes meaningful here.

## 7. Combining ideas

Levers are applied in a fixed order: **price, then marketing, then product**, each on the output of the previous one.
So extra customers from marketing pay the new price. Combined results are not simply the sum of each idea alone,
and the app shows both.

## 8. Headline numbers

- **Revenue and profit:** sum over the forecast horizon, compared with the baseline.
- **Avg customers / month:** mean over the horizon.
- **Extra profit starts:** first month from which cumulative scenario profit minus baseline profit stays above zero. "Never" if the scenario ends behind the baseline.

## 9. Known limits

- Everything uses the median baseline path: no uncertainty yet (Monte Carlo comes in v0.5).
- Price changes take effect immediately, with no gradual customer reaction and no competitor response.
- Customers and revenue are forecast separately, so the implied price can wobble month to month.
- Costs are assumed linear in customers.
- Marketing: no carry-over after spending stops, and the default cost per customer is optimistic.
- Product: no cannibalisation of existing sales.
- Needs the columns `revenue`, `customers`, `costs` (`marketing_spend` optional, treated as 0 if absent).
