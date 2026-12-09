-- Let a user be deleted (a bug from S14a, found in G1's review). Supabase's auth service deletes auth.users as
-- supabase_auth_admin, and the delete cascades to everything the user owns. The collection triggers below then ran as
-- that role, which has no rights on public.collections, so deleting any user with collections failed ("permission
-- denied for table collections"). They only touch updated_at on collections the cascade is already deleting or that
-- belong to the same owner, so they run as their owner (security definer) with search_path '' as before, and nobody
-- may call them directly.
alter function public.collection_items_touch() security definer;
alter function public.collections_touch_parents() security definer;
alter function public.collections_touch_after_delete() security definer;
revoke execute on function public.collection_items_touch() from public, anon, authenticated;
revoke execute on function public.collections_touch_parents() from public, anon, authenticated;
revoke execute on function public.collections_touch_after_delete() from public, anon, authenticated;
