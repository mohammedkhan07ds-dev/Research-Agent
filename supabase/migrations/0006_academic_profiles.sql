begin;
alter table public.profiles
 add column orcid text not null default '' check (orcid = '' or orcid ~ '^[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]$'),
 add column biography text not null default '' check (char_length(biography) <= 2000);

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('orbit-profile-photos', 'orbit-profile-photos', false, 2097152, array['image/jpeg']);

create policy orbit_photo_read on storage.objects for select to authenticated
using (bucket_id = 'orbit-profile-photos' and name = (select auth.uid())::text || '/profile.jpg');
create policy orbit_photo_insert on storage.objects for insert to authenticated
with check (bucket_id = 'orbit-profile-photos' and name = (select auth.uid())::text || '/profile.jpg');
create policy orbit_photo_update on storage.objects for update to authenticated
using (bucket_id = 'orbit-profile-photos' and name = (select auth.uid())::text || '/profile.jpg')
with check (bucket_id = 'orbit-profile-photos' and name = (select auth.uid())::text || '/profile.jpg');
create policy orbit_photo_delete on storage.objects for delete to authenticated
using (bucket_id = 'orbit-profile-photos' and name = (select auth.uid())::text || '/profile.jpg');
commit;
