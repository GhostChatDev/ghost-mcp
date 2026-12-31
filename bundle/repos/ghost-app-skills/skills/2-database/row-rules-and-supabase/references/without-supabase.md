# Row rules on your own PostgreSQL, without Supabase

Worth it when many people's data stands in the same tables and one forgotten `where person_id = ...` would show it to others.
The checks in the server code stay; this is the second lock.

1. The app gets a role of its own. Not the owner of the tables and not a superuser: rules do not count for those.
   ```sql
   create role app_web login password '...';             -- the password goes into the server's secrets, see secrets-and-keys
   alter table notes enable row level security;
   grant select, insert, update, delete on notes to app_web;
   create policy "my own notes" on notes to app_web
     using (person_id = (select nullif(current_setting('app.person_id', true), '')::bigint));
   ```
   Without `with check`, the `using` line is also taken for new and changed rows. Migrations run as the owner, the app as `app_web`.

2. For each request: one transaction, and in it who is asking. The `true` at the end means "only for this transaction". Without it the next person who gets the same connection from the pool is taken for the last one.
   ```ts
   export async function asPerson<T>(personId: string, work: (db: PoolClient) => Promise<T>): Promise<T> {
     const db = await pool.connect();
     try {
       await db.query("begin");
       await db.query("select set_config('app.person_id', $1, true)", [personId]); // from the session, never from the request's body
       const result = await work(db);
       await db.query("commit");
       return result;
     } catch (e) { await db.query("rollback"); throw e; } finally { db.release(); }
   }
   ```

3. Tests: person 1 sees two notes, person 2 one, nobody (no setting) none, and person 2 writing a note for person 1 gets `42501`.

Tried with PostgreSQL 16.16 and `pg` 8.23.1 with exactly these four cases.
