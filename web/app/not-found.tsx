export default function NotFound() {
  return (
    <div className="app" data-theme="dark">
      <main className="page">
        <section className="panel">
          <h1 className="title">Ийм хуудас алга</h1>
          <p className="note">Холбоос буруу эсвэл машин нь манай жагсаалтад байхгүй байна. / This page does not exist.</p>
          <div className="chips"><a className="btn main" href="/">Машины үнэ мэдэх</a><a className="btn" href="/cars">Бүх машин</a></div>
        </section>
      </main>
    </div>
  );
}
