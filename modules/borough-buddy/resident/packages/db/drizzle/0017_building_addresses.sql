CREATE TABLE public.building_addresses (
  building_id uuid PRIMARY KEY REFERENCES public.buildings(id) ON DELETE CASCADE,
  street_address text NOT NULL CHECK (char_length(btrim(street_address)) BETWEEN 1 AND 180)
);

REVOKE ALL ON public.building_addresses FROM PUBLIC;
GRANT SELECT ON public.building_addresses TO borough_api;

ALTER TABLE public.building_addresses ENABLE ROW LEVEL SECURITY;
CREATE POLICY building_addresses_members_read
  ON public.building_addresses FOR SELECT TO borough_api
  USING (
    building_id = NULLIF(current_setting('app.building_id', true), '')::uuid
    AND EXISTS (
      SELECT 1 FROM public.memberships m
      WHERE m.building_id = building_addresses.building_id
        AND m.user_id = NULLIF(current_setting('app.user_id', true), '')::uuid
        AND m.active
    )
  );
