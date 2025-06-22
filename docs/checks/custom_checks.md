# Custom Checks in HyperDQ

!!! warning "Using SQLCheck might suffice"
    `HyperDQ` offers a lot of flexibility out-of-the-box via the [`SQLCheck`](/dqdq/checks/sql_check), and optionally templating it.

    Most likely your use-case is already covered by this.
    Any data quality issue you can express as an SQL query can be identified this way.

!!! warning "Adding a column might suffice"
    Even if you need Python logic that can't be expressed in SQL, using `PythonCheck` is rarely necessary.
    Before using it, ask yourself: "Can I solve this by adding a column to the dataframe before validation?".

    That’s often the more elegant and maintainable solution.


!!! warning "Only available for DataFrames"
    `PythonCheck` is only available when checking DataFrames.

If, after careful consideration, you actually want to execute Python strictly as part of your validation run, the `PythonCheck` allows you to do so.

The idea is you define a Python function that follows a specific contract (explained below), and it will be executed during the validation run.

You can also follow [this tutorial](tutorials/custom_checks_pythoncheck.md).
