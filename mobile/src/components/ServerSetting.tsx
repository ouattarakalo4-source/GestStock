import { Ionicons } from '@expo/vector-icons';
import { useState } from 'react';
import { Pressable } from 'react-native';

import { Sheet } from '@/components/Sheet';
import { Banner, Button, Field, Row, T } from '@/components/ui';
import { DEFAULT_API_URL, getApiUrl, IS_TEST_BUILD, normalizeApiUrl, setApiUrl } from '@/lib/util';
import { colors } from '@/theme';

type Check = { tone: 'success' | 'danger'; title: string; message: string } | null;

async function ping(url: string): Promise<boolean> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 5000);
  try {
    const res = await fetch(`${url}/health`, { signal: controller.signal });
    return res.ok;
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Adresse du serveur, modifiable dans l'APK de test et en développement seulement.
 * Évite de reconstruire l'app quand l'IP du PC change. Invisible dans la version publiée.
 */
export function ServerSetting({ onChange }: { onChange?: () => void } = {}) {
  const [current, setCurrent] = useState(getApiUrl());
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState(current);
  const [check, setCheck] = useState<Check>(null);
  const [testing, setTesting] = useState(false);

  if (!IS_TEST_BUILD) return null;

  const parsed = normalizeApiUrl(value);

  const test = async () => {
    if (!parsed) return;
    setTesting(true);
    setCheck(null);
    const ok = await ping(parsed);
    setCheck(
      ok
        ? { tone: 'success', title: 'Serveur joignable', message: parsed }
        : {
            tone: 'danger',
            title: 'Serveur injoignable',
            message: `${parsed}\nVérifiez que le serveur tourne, que le téléphone est sur le même Wi-Fi que le PC et que l'adresse est celle donnée par ipconfig.`,
          },
    );
    setTesting(false);
  };

  const save = async (url: string | null) => {
    await setApiUrl(url);
    setCurrent(getApiUrl());
    setOpen(false);
    onChange?.();
  };

  return (
    <>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={`Serveur de test : ${current}. Modifier`}
        onPress={() => {
          setValue(current);
          setCheck(null);
          setOpen(true);
        }}
        hitSlop={8}
        style={{ minHeight: 44, justifyContent: 'center' }}
      >
        <Row style={{ justifyContent: 'center', gap: 6 }}>
          <Ionicons name="server-outline" size={14} color={colors.textMuted} />
          <T variant="small" muted>
            Serveur de test : {current.replace(/^https?:\/\//, '')}
          </T>
          <T variant="small" color={colors.primaryText}>
            Modifier
          </T>
        </Row>
      </Pressable>

      <Sheet visible={open} onClose={() => setOpen(false)}>
        <T variant="h2">Adresse du serveur</T>
        <T variant="small" muted>
          Visible uniquement dans la version de test. Saisissez l'adresse IPv4 du PC (commande ipconfig), par exemple 192.168.1.76.
        </T>
        <Field
          label="Adresse"
          icon="server-outline"
          value={value}
          onChangeText={(t) => {
            setValue(t);
            setCheck(null);
          }}
          autoCapitalize="none"
          autoCorrect={false}
          keyboardType="url"
          placeholder="192.168.1.76"
          error={value.trim() && !parsed ? 'Adresse invalide' : null}
          helper={parsed && parsed !== value.trim() ? `Sera utilisée : ${parsed}` : undefined}
        />
        {check && <Banner tone={check.tone} title={check.title} message={check.message} />}
        <Button title="Tester la connexion" kind="secondary" icon="pulse-outline" onPress={test} loading={testing} disabled={!parsed} />
        <Button title="Enregistrer" onPress={() => parsed && save(parsed)} disabled={!parsed} />
        {current !== DEFAULT_API_URL && (
          <Button title={`Revenir à ${DEFAULT_API_URL.replace(/^https?:\/\//, '')}`} kind="ghost" onPress={() => save(null)} />
        )}
      </Sheet>
    </>
  );
}
