/** CU04 Gérer son compte et sa confidentialité (export, deletion) + CU27 notification preference. */
import {useState} from 'react';
import {useNavigate} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Switch} from '@astryxdesign/core/Switch';
import {TextInput} from '@astryxdesign/core/TextInput';
import {CheckboxInput} from '@astryxdesign/core/CheckboxInput';
import {MetadataList, MetadataListItem} from '@astryxdesign/core/MetadataList';
import {api, call} from '../../api/client';
import {useAuth} from '../../auth/AuthContext';
import {useRun} from '../../lib/useApi';
import {formatDateTime} from '../../lib/dates';
import {compteStatut, ROLE_LABEL} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';

export default function ComptePage() {
  const {me, refreshMe, forget} = useAuth();
  const navigate = useNavigate();
  const {run, isPending} = useRun();
  const [password, setPassword] = useState('');
  const [confirmation, setConfirmation] = useState(false);
  if (!me) return null;

  const exportData = async () => {
    const data = await run('export', () => call(api.GET('/compte/export')), t.account.exported);
    if (!data) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type: 'application/json'}));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'pfe-connect-mes-donnees.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <VStack gap={5}>
      <PageHeader title={t.account.title} description={t.account.text} />
      <Grid columns={{minWidth: 340, max: 2}} gap={4} align="start">
        <Card>
          <VStack gap={4}>
            <MetadataList label={{width: 170}}>
              <MetadataListItem label={t.account.email}>
                <Text>{me.email}</Text>
              </MetadataListItem>
              <MetadataListItem label={t.account.role}>
                <Text>{ROLE_LABEL[me.role] ?? me.role}</Text>
              </MetadataListItem>
              <MetadataListItem label={t.account.status}>
                <StatusBadge status={compteStatut(me.statut)} />
              </MetadataListItem>
              {me.date_consentement && (
                <MetadataListItem label={t.account.consent}>
                  <Text>{formatDateTime(me.date_consentement)}</Text>
                </MetadataListItem>
              )}
            </MetadataList>
            <Switch
              label={t.account.emailPref}
              description={t.account.emailPrefHint}
              value={me.recevoir_emails}
              onChange={async v => {
                await run('pref', () => call(api.PATCH('/compte/preferences', {body: {recevoir_emails: v}})), t.account.prefSaved);
                await refreshMe();
              }}
            />
            <VStack gap={2}>
              <Text color="secondary">{t.account.exportHint}</Text>
              <HStack>
                <Button label={t.account.export} variant="secondary" isLoading={isPending('export')} onClick={() => void exportData()} />
              </HStack>
            </VStack>
          </VStack>
        </Card>
        <Card>
          <VStack gap={3}>
            <Heading level={2}>{t.account.deleteTitle}</Heading>
            <Text>{t.account.deleteText}</Text>
            <TextInput label={t.account.passwordToConfirm} value={password} onChange={setPassword} type="password" autoComplete="current-password" />
            <CheckboxInput label={t.account.deleteConfirm} value={confirmation} onChange={setConfirmation} />
            <HStack justify="end">
              <Button
                label={t.account.deleteSubmit}
                variant="destructive"
                isDisabled={!password || !confirmation}
                isLoading={isPending('delete')}
                onClick={async () => {
                  const r = await run('delete', () => call(api.DELETE('/compte', {body: {password, confirmation}})), t.account.deleted);
                  if (r) {
                    forget();
                    navigate('/offres');
                  }
                }}
              />
            </HStack>
          </VStack>
        </Card>
      </Grid>
    </VStack>
  );
}
