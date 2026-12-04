/** Lets every Astryx link (SideNavItem, Button href, Link) navigate with React Router. */
import type {ComponentProps, Ref} from 'react';
import {Link} from 'react-router';

type Props = Omit<ComponentProps<'a'>, 'href'> & {href?: string; ref?: Ref<HTMLAnchorElement>};

export function RouterLink({href = '', ref, ...rest}: Props) {
  if (/^(https?:|blob:|mailto:)/.test(href) || rest.target === '_blank') return <a ref={ref} href={href} {...rest} />;
  return <Link ref={ref} to={href} {...rest} />;
}
