-- ============================================================================
-- Transicion no destructiva Fase 01 -> Fase 02 (AUTH_USER_MODEL con UUID)
-- Uso exclusivo en bases de datos creadas en Fase 01 donde auth_user,
-- django_admin_log y token_blacklist_outstandingtoken estan vacias.
-- NO borra el volumen PostgreSQL ni la tabla auditoria_registros.
-- ============================================================================

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'auth_user') THEN
        IF (SELECT count(*) FROM auth_user) > 0 THEN
            RAISE EXCEPTION 'ABORTANDO: auth_user contiene registros. Se requiere migracion manual de datos.';
        END IF;
    END IF;

    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'django_admin_log') THEN
        IF (SELECT count(*) FROM django_admin_log) > 0 THEN
            RAISE EXCEPTION 'ABORTANDO: django_admin_log contiene registros.';
        END IF;
    END IF;

    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'token_blacklist_outstandingtoken') THEN
        IF (SELECT count(*) FROM token_blacklist_outstandingtoken) > 0 THEN
            RAISE EXCEPTION 'ABORTANDO: token_blacklist_outstandingtoken contiene registros.';
        END IF;
    END IF;
END
$$;

DROP TABLE IF EXISTS django_admin_log CASCADE;
DROP TABLE IF EXISTS token_blacklist_blacklistedtoken CASCADE;
DROP TABLE IF EXISTS token_blacklist_outstandingtoken CASCADE;
DELETE FROM django_migrations WHERE app IN ('admin', 'token_blacklist');
