Feature: Safe session exports
  Scenario: Export a public session without revealing private related names
    Given a public session linked to private planning and a private exercise
    And another authenticated client
    When I export the session to Excel
    Then private planning and exercise names are hidden while set metrics are preserved

  Scenario: Export text accepted by the API to Excel
    Given a session with XML control characters
    When I export the session to Excel
    Then the observation is exported without invalid XML characters

  Scenario: Keep dynamic and isometric volumes separate
    Given a session with dynamic and isometric sets
    When I export the session to Excel
    Then dynamic and isometric volumes have separate totals and units
