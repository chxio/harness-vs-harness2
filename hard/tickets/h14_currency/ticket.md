# Expenses in other currencies

- `PUT /<wid>/rates/<currency>/<date>` with `rate`, for owners: the price of one unit in rupees from that day
  on, a string with up to 6 decimals such as `"83.125"`, more than zero. A currency is three capital
  letters, not `INR`. Wrong parts of the address are the field errors `invalid_currency` and
  `invalid_date`. Setting the same day again replaces the rate. It answers with `currency`, `date` and
  `rate` with 6 decimals.
- An expense can have a `currency` when it is created or edited, at first `INR`. Its `amount` is then in
  that currency. Every expense in the API gets `currency` and `rupees`, the value in rupees, rounded
  half up to a paisa.
- The rate is the newest one on or before the day of the expense. Without one, the field error for
  `currency` is `no_rate`.
- The value in rupees is fixed when the expense is saved. It is worked out again only when an edit
  changes the amount, the currency or the date. Later changes to rates do not touch it.
- The summary adds up rupees.
