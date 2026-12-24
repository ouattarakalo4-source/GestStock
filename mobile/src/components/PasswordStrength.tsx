import { Ionicons } from '@expo/vector-icons';
import * as Crypto from 'expo-crypto';
import { useEffect, useMemo, useRef, useState } from 'react';
import { AccessibilityInfo, Animated, Easing, Pressable, Text, View, type TextInputInstance } from 'react-native';

import { Field, IconButton, Row, T } from '@/components/ui';
import {
  evaluatePassword,
  generatePassword,
  MIN_LENGTH,
  PASSPHRASE_LENGTH,
  type PasswordChecks,
  type PasswordEvaluation,
} from '@/lib/passwordStrength';
import { colors, font, radius, spacing } from '@/theme';

/** Couleur de chaque niveau : Très faible → Très fort. La couleur n'est jamais seule : le niveau est écrit. */
export const LEVEL_COLORS = [colors.danger, colors.caution, colors.warning, colors.success, colors.success];
const LEVEL_HINTS = [
  'Se devine en quelques secondes.',
  'Plusieurs critères ne sont pas respectés.',
  'Protection acceptable, encore améliorable.',
  'Long et difficile à deviner.',
  'Long, unique et très imprévisible.',
];

/**
 * Jauge : barre de progression et niveau sur une ligne (point de couleur + mot, jamais la couleur
 * seule), puis une phrase d'explication. Animation courte, coupée si « Réduire les animations ».
 */
export function StrengthMeter({ evaluation }: { evaluation: PasswordEvaluation }) {
  const { score, level } = evaluation;
  const progress = useRef(new Animated.Value(0)).current;
  const [reduceMotion, setReduceMotion] = useState(false);
  useEffect(() => {
    void AccessibilityInfo.isReduceMotionEnabled().then(setReduceMotion);
  }, []);
  const target = score < 0 ? 0 : (score + 1) / 5;
  useEffect(() => {
    if (reduceMotion) progress.setValue(target);
    else Animated.timing(progress, { toValue: target, duration: 260, easing: Easing.out(Easing.exp), useNativeDriver: false }).start();
  }, [target, reduceMotion, progress]);

  const color = score < 0 ? colors.borderStrong : LEVEL_COLORS[score];
  return (
    <View style={{ gap: 6 }}>
      <Row style={{ gap: spacing.md }}>
        <View
          accessibilityRole="progressbar"
          accessibilityLabel="Sécurité du mot de passe"
          accessibilityValue={{ min: 0, max: 5, now: score < 0 ? 0 : score + 1, text: level || 'Aucun mot de passe saisi' }}
          style={{ flex: 1, height: 6, borderRadius: radius.pill, backgroundColor: colors.sunk, overflow: 'hidden' }}
        >
          <Animated.View
            style={{
              height: '100%',
              borderRadius: radius.pill,
              backgroundColor: color,
              width: progress.interpolate({ inputRange: [0, 1], outputRange: ['0%', '100%'] }),
            }}
          />
        </View>
        <Row style={{ gap: 6, minWidth: 84, justifyContent: 'flex-end' }}>
          {score === 4 ? (
            <Ionicons name="shield-checkmark" size={14} color={color} />
          ) : score >= 0 ? (
            <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: color }} />
          ) : null}
          <Text accessibilityLiveRegion="polite" style={[font.label, { color }]}>
            {level}
          </Text>
        </Row>
      </Row>
      <T variant="small" muted>
        {score < 0 ? `${MIN_LENGTH} caractères minimum. Une phrase de plusieurs mots fonctionne très bien.` : LEVEL_HINTS[score]}
      </T>
    </View>
  );
}

const CRITERIA: { key: keyof PasswordChecks; label: string; spoken: string; optionalWhenLong?: boolean }[] = [
  { key: 'length', label: `${MIN_LENGTH} caractères min.`, spoken: `Au moins ${MIN_LENGTH} caractères` },
  { key: 'upper', label: 'Majuscule', spoken: 'Une lettre majuscule', optionalWhenLong: true },
  { key: 'lower', label: 'Minuscule', spoken: 'Une lettre minuscule', optionalWhenLong: true },
  { key: 'digit', label: 'Chiffre', spoken: 'Un chiffre', optionalWhenLong: true },
  { key: 'special', label: 'Caractère spécial', spoken: 'Un caractère spécial', optionalWhenLong: true },
  { key: 'notCommon', label: 'Pas un mot courant', spoken: 'Aucun mot de passe courant détecté' },
  { key: 'notPersonal', label: 'Rien de personnel', spoken: 'Aucune information personnelle' },
];

/** Liste des critères, mise à jour à chaque frappe : coche verte si respecté, cercle neutre sinon. */
export function PasswordChecklist({ evaluation }: { evaluation: PasswordEvaluation }) {
  const empty = evaluation.length === 0;
  const long = evaluation.length >= PASSPHRASE_LENGTH;
  // Deux colonnes dès que la place le permet (téléphone, tablette), une seule sur un écran étroit.
  const [twoColumns, setTwoColumns] = useState(true);
  return (
    <View style={{ gap: 6 }}>
      <View
        onLayout={(e) => setTwoColumns(e.nativeEvent.layout.width >= 300)}
        style={{ flexDirection: 'row', flexWrap: 'wrap', rowGap: 6 }}
      >
        {CRITERIA.map(({ key, label, spoken, optionalWhenLong }) => {
          const ok = !empty && evaluation.checks[key];
          return (
            <View
              key={key}
              accessible
              accessibilityLabel={`${spoken} : ${ok ? 'respecté' : 'non respecté'}`}
              style={{ flexDirection: 'row', alignItems: 'center', gap: 6, width: twoColumns ? '50%' : '100%', paddingRight: 6 }}
            >
              <Ionicons name={ok ? 'checkmark-circle' : 'ellipse-outline'} size={16} color={ok ? colors.success : colors.textDisabled} />
              <T variant="small" color={ok ? colors.text : colors.textMuted} style={{ flexShrink: 1 }}>
                {label}
                {optionalWhenLong && long && !ok ? ' · facultatif' : ''}
              </T>
            </View>
          );
        })}
      </View>
      {!empty && !(evaluation.checks.upper && evaluation.checks.lower && evaluation.checks.digit && evaluation.checks.special) && (
        <T variant="small" muted>
          À partir de {PASSPHRASE_LENGTH} caractères, une phrase de plusieurs mots suffit : majuscules, chiffres et symboles deviennent facultatifs.
        </T>
      )}
    </View>
  );
}

/** Règles transmises au générateur de mots de passe d'iOS (trousseau) : 16 caractères et plus, 3 types. */
const IOS_PASSWORD_RULES = `minlength: ${PASSPHRASE_LENGTH}; maxlength: 128; required: lower; required: upper; required: digit;`;

/** Vrai quand le mot de passe respecte les exigences minimales et que la confirmation correspond. */
export function newPasswordReady(evaluation: PasswordEvaluation, password: string, confirm?: string): boolean {
  return evaluation.meetsMinimum && (confirm === undefined || confirm === password);
}

/**
 * Création d'un mot de passe : champ avec affichage / masquage, génération d'un mot de passe sûr,
 * jauge de sécurité, conseils, critères en direct et confirmation.
 *
 * `personal` : nom, téléphone, e-mail, boutique… (jamais envoyés ailleurs, seulement comparés ici).
 * Sans `onChangeConfirm`, pas de champ de confirmation (ex. mot de passe provisoire d'un membre).
 */
export function NewPasswordFields({
  password,
  onChangePassword,
  confirm,
  onChangeConfirm,
  personal = [],
  label = 'Mot de passe',
  autoFocus,
  initiallyVisible = false,
}: {
  password: string;
  onChangePassword: (v: string) => void;
  confirm?: string;
  onChangeConfirm?: (v: string) => void;
  personal?: string[];
  label?: string;
  autoFocus?: boolean;
  initiallyVisible?: boolean;
}) {
  const [show, setShow] = useState(initiallyVisible);
  const [generated, setGenerated] = useState(false);
  // Erreurs affichées seulement après la saisie (champ quitté), jamais pendant la frappe :
  // la jauge et les critères suffisent à guider en direct.
  const [passwordLeft, setPasswordLeft] = useState(false);
  const [confirmLeft, setConfirmLeft] = useState(false);
  const confirmRef = useRef<TextInputInstance>(null);
  const evaluation = useMemo(() => evaluatePassword(password, personal), [password, personal]);
  const withConfirm = !!onChangeConfirm;
  const mismatch = withConfirm && !!confirm && confirm !== password && (confirmLeft || confirm.length >= password.length);
  const matches = withConfirm && !!confirm && confirm === password;

  const fieldError = passwordLeft && password.length > 0 && !evaluation.meetsMinimum ? evaluation.problem : null;
  // Conseils : rien à ajouter pour un mot de passe « Très fort » ; pas de doublon avec le message d'erreur du champ.
  const suggestions =
    evaluation.score === 4
      ? []
      : evaluation.suggestions.filter((s) => !(fieldError && (s.startsWith('Ce mot de passe fait partie') || s.startsWith('N’utilisez pas'))));

  const generate = () => {
    const pw = generatePassword((n) => Crypto.getRandomBytes(n));
    onChangePassword(pw);
    onChangeConfirm?.(pw);
    setPasswordLeft(false);
    setConfirmLeft(false);
    setShow(true);
    setGenerated(true);
  };

  return (
    <View style={{ gap: spacing.md }}>
      <View style={{ gap: 6 }}>
        <Field
          testID="mot-de-passe"
          label={label}
          icon="lock-closed-outline"
          value={password}
          onChangeText={(v) => {
            setGenerated(false);
            onChangePassword(v);
          }}
          onBlur={() => setPasswordLeft(true)}
          secureTextEntry={!show}
          autoCapitalize="none"
          autoCorrect={false}
          spellCheck={false}
          autoComplete="new-password"
          textContentType="newPassword"
          // iOS : le mot de passe fort proposé par le trousseau respecte nos exigences.
          passwordRules={IOS_PASSWORD_RULES}
          autoFocus={autoFocus}
          maxLength={128}
          returnKeyType={withConfirm ? 'next' : 'done'}
          submitBehavior={withConfirm ? 'submit' : 'blurAndSubmit'}
          onSubmitEditing={() => confirmRef.current?.focus()}
          error={fieldError}
          right={
            <IconButton
              icon={show ? 'eye-off-outline' : 'eye-outline'}
              label={show ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
              color={colors.textMuted}
              onPress={() => setShow(!show)}
            />
          }
        />
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Générer un mot de passe sûr"
          onPress={generate}
          hitSlop={8}
          style={({ pressed }) => ({ flexDirection: 'row', alignItems: 'center', gap: 6, alignSelf: 'flex-start', minHeight: 44, opacity: pressed ? 0.6 : 1 })}
        >
          <Ionicons name="sparkles-outline" size={16} color={colors.primaryText} />
          <Text style={[font.label, { color: colors.primaryText }]}>Générer un mot de passe sûr</Text>
        </Pressable>
        {generated && (
          <Row style={{ gap: 8, alignItems: 'flex-start' }}>
            <Ionicons name="information-circle" size={16} color={colors.info} style={{ marginTop: 2 }} />
            <T variant="small" color={colors.textMuted} style={{ flex: 1 }}>
              Mot de passe généré et affiché : notez-le ou enregistrez-le dans votre gestionnaire de mots de passe avant de continuer.
            </T>
          </Row>
        )}
      </View>

      {/* Jauge, critères puis conseils : groupés sous le champ, sans carte (la feuille du bas en est déjà une). */}
      <View style={{ gap: spacing.md }}>
        <StrengthMeter evaluation={evaluation} />
        <PasswordChecklist evaluation={evaluation} />
        {suggestions.length > 0 && (
          <View style={{ gap: 4 }}>
            {suggestions.map((s) => (
              <Row key={s} style={{ gap: 8, alignItems: 'flex-start' }}>
                <Ionicons name="bulb-outline" size={14} color={colors.warning} style={{ marginTop: 2 }} />
                <T variant="small" style={{ flex: 1 }}>
                  {s}
                </T>
              </Row>
            ))}
          </View>
        )}
      </View>

      {withConfirm && (
        <View style={{ gap: 6 }}>
          <Field
            testID="mot-de-passe-confirmation"
            ref={confirmRef}
            label="Confirmer le mot de passe"
            icon="lock-closed-outline"
            value={confirm ?? ''}
            onChangeText={onChangeConfirm}
            onBlur={() => setConfirmLeft(true)}
            secureTextEntry={!show}
            autoCapitalize="none"
            autoCorrect={false}
            spellCheck={false}
            autoComplete="new-password"
            textContentType="newPassword"
            passwordRules={IOS_PASSWORD_RULES}
            maxLength={128}
            returnKeyType="done"
            error={mismatch ? 'Les deux mots de passe sont différents.' : null}
          />
          {matches && (
            <Row style={{ gap: 6 }}>
              <Ionicons name="checkmark-circle" size={14} color={colors.success} />
              <T variant="small" color={colors.success}>
                Les deux mots de passe correspondent.
              </T>
            </Row>
          )}
        </View>
      )}
    </View>
  );
}
