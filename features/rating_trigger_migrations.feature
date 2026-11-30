Feature: Preserve existing rating guards during rollback
  Scenario Outline: Restore the original rating guards after reverting a migration
    Given a database with "<state>" rating guards
    When I apply and revert the rating guard migration
    Then the original objects and data are restored exactly

    Examples:
      | state       |
      | absent      |
      | preexisting |
      | mixed       |
