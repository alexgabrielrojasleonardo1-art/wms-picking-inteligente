-- ============================================================================
-- Inicializacion de extensiones PostgreSQL para Picking Inteligente
-- Ejecutado automaticamente en el primer arranque del contenedor PostgreSQL.
-- El esquema de tablas y migraciones es gestionado por Django ORM.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "unaccent";
