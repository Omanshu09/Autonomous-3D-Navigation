import type { AppProps } from 'next/app';
import Head from 'next/head';
import '../app/globals.css';
import '../app/dashboard.css';

export default function App({ Component, pageProps }: AppProps) {
  return (
    <>
      <Head>
        <title>VAVETEK | 3D Navigation</title>
        <meta name="description" content="Autonomous route planning engineering dashboard" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
      </Head>
      <Component {...pageProps} />
    </>
  );
}
