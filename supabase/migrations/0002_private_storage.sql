-- TZ Orbit 0002: private artifacts; policies are constrained to the JWT owner's prefix.
begin;
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types) values
 ('orbit-documents','orbit-documents',false,10485760,array['text/plain','text/markdown','application/pdf','application/vnd.openxmlformats-officedocument.wordprocessingml.document']),
 ('orbit-artifacts','orbit-artifacts',false,52428800,array['text/plain','text/markdown','application/pdf','application/vnd.openxmlformats-officedocument.wordprocessingml.document'])
on conflict(id) do update set public=false,file_size_limit=excluded.file_size_limit,allowed_mime_types=excluded.allowed_mime_types;
create policy orbit_private_read on storage.objects for select to authenticated using
 (bucket_id in ('orbit-documents','orbit-artifacts') and (storage.foldername(name))[1]=(select auth.uid()::text));
create policy orbit_private_insert on storage.objects for insert to authenticated with check
 (bucket_id in ('orbit-documents','orbit-artifacts') and (storage.foldername(name))[1]=(select auth.uid()::text));
create policy orbit_private_update on storage.objects for update to authenticated using
 (bucket_id in ('orbit-documents','orbit-artifacts') and (storage.foldername(name))[1]=(select auth.uid()::text)) with check
 (bucket_id in ('orbit-documents','orbit-artifacts') and (storage.foldername(name))[1]=(select auth.uid()::text));
create policy orbit_private_delete on storage.objects for delete to authenticated using
 (bucket_id in ('orbit-documents','orbit-artifacts') and (storage.foldername(name))[1]=(select auth.uid()::text));
commit;
