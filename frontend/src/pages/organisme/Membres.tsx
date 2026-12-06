/** CU17 Créer et mettre à jour un organisme, its members (add a representative: activation link by email; remove). */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {TextInput} from '@astryxdesign/core/TextInput';
import {Button} from '@astryxdesign/core/Button';
import {Banner} from '@astryxdesign/core/Banner';
import {ResponsiveTable} from '../../components/ResponsiveTable';
import {api, call, type Schemas} from '../../api/client';
import {useAuth} from '../../auth/AuthContext';
import {useApi, useRun} from '../../lib/useApi';
import {compteStatut} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {Loaded} from '../../components/States';

type M = Schemas['RepresentantOut'];
const EMPTY = {email: '', prenom: '', nom: '', fonction: ''};

export default function MembresPage() {
  const {me} = useAuth();
  const list = useApi(() => call(api.GET('/organisme/membres')));
  const [f, setF] = useState(EMPTY);
  const [link, setLink] = useState<string | null>(null);
  const {run, isPending} = useRun();
  const add = async () => {
    const r = await run('add', () => call(api.POST('/organisme/membres', {body: {...f, fonction: f.fonction.trim() || null}})), t.org.memberAdded);
    if (r) {
      setF(EMPTY);
      setLink(r.lien_activation ?? null);
      await list.reload();
    }
  };
  const columns = [
    {
      key: 'nom',
      header: t.admin.name,
      renderCell: (m: M) => (
        <VStack gap={0.5}>
          <Text weight="semibold">{`${m.prenom} ${m.nom}${m.id === me?.representant?.id ? ` (${t.org.you})` : ''}`}</Text>
          <Text type="supporting" color="secondary">
            {[m.fonction, m.email].filter(Boolean).join(' · ')}
          </Text>
        </VStack>
      ),
    },
    {key: 'statut', header: t.org.status, renderCell: (m: M) => <StatusBadge status={compteStatut(m.statut_compte)} />},
    {
      key: 'retirer',
      header: '',
      renderCell: (m: M) =>
        m.id !== me?.representant?.id && (
          <Button
            label={t.org.removeMember}
            size="sm"
            variant="ghost"
            isLoading={isPending(`r${m.id}`)}
            onClick={async () => {
              await run(`r${m.id}`, () => call(api.DELETE('/organisme/membres/{membre_id}', {params: {path: {membre_id: m.id}}})), t.org.memberRemoved);
              await list.reload();
            }}
          />
        ),
    },
  ];
  return (
    <VStack gap={5}>
      <PageHeader title={t.org.membersTitle} description={t.org.membersText} />
      <Loaded state={list}>
        {rows => (
          <Card padding={0}>
            <ResponsiveTable data={rows} columns={columns} idKey="id" />
          </Card>
        )}
      </Loaded>
      <Card>
        <VStack gap={3}>
          <Heading level={2}>{t.org.addMember}</Heading>
          <Grid columns={{minWidth: 220, max: 2}} gap={3}>
            <TextInput label={t.signup.firstName} value={f.prenom} onChange={prenom => setF({...f, prenom})} isRequired />
            <TextInput label={t.signup.lastName} value={f.nom} onChange={nom => setF({...f, nom})} isRequired />
            <TextInput label={t.auth.email} value={f.email} onChange={email => setF({...f, email})} type="email" isRequired />
            <TextInput label={t.signup.role} value={f.fonction} onChange={fonction => setF({...f, fonction})} isOptional />
          </Grid>
          {link && (
            <Banner
              status="info"
              title={t.org.activationLink}
              description={link}
              container="card"
              endContent={<Button label={t.auth.openLink} size="sm" href={new URL(link).pathname + new URL(link).search} />}
            />
          )}
          <HStack justify="end">
            <Button label={t.org.addMember} variant="primary" isDisabled={!f.email.trim() || !f.prenom.trim() || !f.nom.trim()} isLoading={isPending('add')} onClick={() => void add()} />
          </HStack>
        </VStack>
      </Card>
    </VStack>
  );
}
