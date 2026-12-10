from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("finanzas", "0001_initial")]

    operations = [
        migrations.RunSQL(
            sql="""
                CREATE FUNCTION finanzas_proteger_registro_mensual()
                RETURNS trigger LANGUAGE plpgsql AS $$
                DECLARE
                    anterior bigint;
                    siguiente bigint;
                    periodo record;
                BEGIN
                    IF TG_TABLE_NAME = 'finanzas_reservaexterna' THEN
                        IF TG_OP <> 'INSERT' THEN
                            SELECT periodo_id INTO anterior FROM finanzas_informeexterno WHERE id = OLD.informe_id;
                        END IF;
                        IF TG_OP <> 'DELETE' THEN
                            SELECT periodo_id INTO siguiente FROM finanzas_informeexterno WHERE id = NEW.informe_id;
                        END IF;
                    ELSE
                        IF TG_OP <> 'INSERT' THEN anterior := OLD.periodo_id; END IF;
                        IF TG_OP <> 'DELETE' THEN siguiente := NEW.periodo_id; END IF;
                    END IF;
                    FOR periodo IN
                        SELECT cerrado_en FROM finanzas_periodo
                        WHERE id IN (anterior, siguiente) ORDER BY id FOR UPDATE
                    LOOP
                        IF periodo.cerrado_en IS NOT NULL THEN
                            RAISE EXCEPTION 'El período está cerrado' USING ERRCODE = '23514';
                        END IF;
                    END LOOP;
                    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
                    RETURN NEW;
                END;
                $$;
                CREATE TRIGGER finanzas_movimiento_periodo_abierto
                BEFORE INSERT OR UPDATE OR DELETE ON finanzas_movimiento
                FOR EACH ROW EXECUTE FUNCTION finanzas_proteger_registro_mensual();
                CREATE TRIGGER finanzas_liquidacion_periodo_abierto
                BEFORE INSERT OR UPDATE OR DELETE ON finanzas_liquidacion
                FOR EACH ROW EXECUTE FUNCTION finanzas_proteger_registro_mensual();
                CREATE TRIGGER finanzas_informe_periodo_abierto
                BEFORE INSERT OR UPDATE OR DELETE ON finanzas_informeexterno
                FOR EACH ROW EXECUTE FUNCTION finanzas_proteger_registro_mensual();
                CREATE TRIGGER finanzas_reserva_periodo_abierto
                BEFORE INSERT OR UPDATE OR DELETE ON finanzas_reservaexterna
                FOR EACH ROW EXECUTE FUNCTION finanzas_proteger_registro_mensual();

                CREATE FUNCTION finanzas_proteger_cierre()
                RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN
                    IF OLD.cerrado_en IS NOT NULL THEN
                        RAISE EXCEPTION 'El período está cerrado' USING ERRCODE = '23514';
                    END IF;
                    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
                    RETURN NEW;
                END;
                $$;
                CREATE TRIGGER finanzas_periodo_cerrado_inmutable
                BEFORE UPDATE OR DELETE ON finanzas_periodo
                FOR EACH ROW EXECUTE FUNCTION finanzas_proteger_cierre();
            """,
            reverse_sql="""
                DROP TRIGGER finanzas_periodo_cerrado_inmutable ON finanzas_periodo;
                DROP FUNCTION finanzas_proteger_cierre();
                DROP TRIGGER finanzas_reserva_periodo_abierto ON finanzas_reservaexterna;
                DROP TRIGGER finanzas_informe_periodo_abierto ON finanzas_informeexterno;
                DROP TRIGGER finanzas_liquidacion_periodo_abierto ON finanzas_liquidacion;
                DROP TRIGGER finanzas_movimiento_periodo_abierto ON finanzas_movimiento;
                DROP FUNCTION finanzas_proteger_registro_mensual();
            """,
        ),
    ]
