# 3. Append-only audit enforced by the database

**Decision.** The API connects as a role that can only insert into and read `case_events`. Another
role owns the schema.

**Why.** A bug or an injected query in the API still cannot change history. Checks in application
code alone would not stop that.

**Cost.** Two sets of database credentials. The owner role can still change rows, so its password
must stay out of the running API.
