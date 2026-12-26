LOCK TABLE cliente IN ACCESS EXCLUSIVE MODE;
DO $$ BEGIN
 IF EXISTS(SELECT FROM cliente WHERE email IS DISTINCT FROM contato_email)
 OR (SELECT ultimo FROM progresso WHERE id=1) IS DISTINCT FROM (SELECT max(id) FROM cliente)
 OR EXISTS(SELECT FROM pg_stat_activity WHERE application_name IN ('v1','v2c','job'))
 THEN RAISE EXCEPTION 'Passagem bloqueada'; END IF;
END $$;
DROP TRIGGER compat ON cliente;
DROP FUNCTION copiar();
ALTER TABLE cliente DROP COLUMN contato_email;
