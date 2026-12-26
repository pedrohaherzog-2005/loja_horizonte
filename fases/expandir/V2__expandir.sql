ALTER TABLE cliente ADD COLUMN email text;
CREATE FUNCTION copiar() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN NEW.email := NEW.contato_email; RETURN NEW; END $$;
CREATE TRIGGER compat BEFORE INSERT OR UPDATE ON cliente FOR EACH ROW EXECUTE FUNCTION copiar();
CREATE TABLE progresso(id int primary key,ultimo int);
INSERT INTO progresso VALUES(1,0);
