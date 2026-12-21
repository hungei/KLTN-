import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight, ShieldCheck, Star,
  Truck, Gift, RotateCcw,
  ShoppingCart, PhoneCall
} from 'lucide-react'
import { getProducts, getFeaturedProducts } from '../services/product.service.js'
import api from '../services/api.js'
import ProductCard from '../components/ProductCard/ProductCard.jsx'
import { SkeletonGrid } from '../components/Loading/SkeletonCard.jsx'
import FeaturedDevices from '../components/TechShowcase/FeaturedDevices.jsx'
import HeroSlider from '../components/HeroSlider/HeroSlider.jsx'
import laptopHeroImg from '../assets/images/laptop_hero.png'
import laptopCategoryImg from '../assets/images/home-categories/laptop.webp'
import pcCategoryImg from '../assets/images/home-categories/pc.webp'
import componentCategoryImg from '../assets/images/home-hardware/gpu.webp'
import monitorCategoryImg from '../assets/images/home-categories/monitor.webp'
import keyboardCategoryImg from '../assets/images/home-categories/keyboard.webp'
import mouseCategoryImg from '../assets/images/home-categories/mouse.webp'
import { GEARVN_NEWS } from '../data/gearvnNewsData.js'
import { formatPrice } from '../utils/formatPrice.js'
import { useCart } from '../context/CartContext.jsx'
import { useToast } from '../context/ToastContext.jsx'
import './Home.css'

const STORE_CATEGORIES = [
  { label: 'Laptop', image: laptopCategoryImg, href: '/products?category=laptop' },
  { label: 'Máy tính PC', image: pcCategoryImg, href: '/products?category=pc' },
  { label: 'Linh kiện', image: componentCategoryImg, href: '/products?category=linhkien' },
  { label: 'Màn hình', image: monitorCategoryImg, href: '/products?category=monitor' },
  { label: 'Bàn phím', image: keyboardCategoryImg, href: '/products?category=keyboard' },
  { label: 'Chuột', image: mouseCategoryImg, href: '/products?category=mouse' },
]

const SERVICE_PILLARS = [
  {
    icon: Truck,
    title: 'Giao Hàng Hỏa Tốc 2H',
    sub: 'Miễn phí vận chuyển toàn quốc',
  },
  {
    icon: ShieldCheck,
    title: 'Bảo Hành Chính Hãng',
    sub: 'Cam kết từ 12 – 36 tháng',
  },
  {
    icon: RotateCcw,
    title: 'Đổi Mới Trong 30 Ngày',
    sub: '1 đổi 1 tận nơi nếu lỗi NSX',
  },
  {
    icon: PhoneCall,
    title: 'Hỗ Trợ Kỹ Thuật 24/7',
    sub: 'Kỹ sư phần cứng & Trợ lý AI',
  },
  {
    icon: Gift,
    title: 'Quà Tặng & Ưu Đãi',
    sub: 'Bộ quà Gear cho đơn đầu tiên',
  },
]

const PARTNER_BRANDS = ['ASUS', 'MSI', 'DELL', 'HP', 'LENOVO', 'NVIDIA', 'AMD', 'CORSAIR', 'BENQ', 'GIGABYTE', 'SAMSUNG']

export const CUSTOMER_REVIEWS = [
  {
    name: 'Nguyễn Minh Quân',
    role: 'Kỹ sư Dựng hình 3D & Kiến trúc',
    comment: 'Mình tự ráp dàn Workstation RTX 4080 Super trên tính năng PC Builder 3D của shop. Hệ thống kiểm tra sẵn chiều dài card và nguồn ATX 3.0 rất chuẩn, nhận máy sau 2 tiếng đóng gói cực kỳ chắc chắn.',
    rating: 5,
    product: 'Dàn PC Workstation Core i9-14900K',
  },
  {
    name: 'Trần Hoàng Hải',
    role: 'Lập trình viên AI / Machine Learning',
    comment: 'Giá laptop ROG Zephyrus và linh kiện RAM DDR5 ở đây tốt hơn mặt bằng chung, có xuất hóa đơn VAT điện tử ngay sau khi thanh toán VietQR. Dịch vụ hỗ trợ kỹ thuật rất có tâm.',
    rating: 5,
    product: 'ASUS ROG Zephyrus G16 OLED',
  },
  {
    name: 'Lê Thu Trang',
    role: 'Designer & Content Creator',
    comment: 'Bảng so sánh thông số trực quan giúp mình dễ dàng chọn được màn hình Asus ProArt chuẩn màu 100% sRGB. Giao diện sáng rõ, dễ tra cứu bảo hành điện tử theo số serial.',
    rating: 5,
    product: 'Màn hình ASUS ProArt 27" 2K',
  },
]

export default function Home() {
  const [allProducts, setAllProducts] = useState([])
  const [laptops, setLaptops] = useState([])
  const [components, setComponents] = useState([])
  const [weeklyDealsData, setWeeklyDealsData] = useState([])
  const [bestsellers, setBestsellers] = useState([])
  const [homeNews, setHomeNews] = useState([])
  const [loading, setLoading] = useState(true)
  const [loadFailed, setLoadFailed] = useState(false)
  const { add } = useCart()
  const { addToast } = useToast()

  useEffect(() => {
    Promise.allSettled([getFeaturedProducts(4), getProducts(), api.get('/news', { params: { limit: 4 } })])
      .then(([featRes, allRes, newsRes]) => {
        if (newsRes.status === 'fulfilled') {
          const payload = newsRes.value?.data
          const arr = Array.isArray(payload) ? payload : (payload?.items || payload?.articles || [])
          if (arr.length > 0) setHomeNews(arr.slice(0, 4))
        }
        const items = allRes.status === 'fulfilled'
          ? (Array.isArray(allRes.value) ? allRes.value : (allRes.value?.items || []))
          : []
        setAllProducts(items)

        if (featRes.status === 'fulfilled' && featRes.value) {
          setLaptops(featRes.value.laptops || [])
          setComponents(featRes.value.components || [])
          setWeeklyDealsData(featRes.value.weeklyDeals || [])
          setBestsellers(featRes.value.bestsellers || [])
        } else if (items.length > 0) {
          setLaptops(items.filter(p => p.category === 'laptop' && (p.stock ?? 1) > 0).slice(0, 4))
          setComponents(items.filter(p => (p.category === 'linhkien' || p.category === 'pc') && (p.stock ?? 1) > 0).slice(0, 4))
        } else {
          setLoadFailed(true)
        }
      })
      .catch(() => {
        setLoadFailed(true)
      })
      .finally(() => setLoading(false))
  }, [])

  const weeklyDeals = useMemo(() => {
    if (weeklyDealsData.length > 0) return weeklyDealsData
    return allProducts
      .filter(product => Number(product.discount) > 0 || Number(product.original_price) > Number(product.price))
      .slice(0, 2)
  }, [weeklyDealsData, allProducts])

  return (
    <div className="home-page">
      <aside className="home-promo-rails" aria-label="Khám phá sản phẩm">
        <Link to="/products?category=laptop" className="home-promo-rail home-promo-laptop">
          <span>Laptop</span>
          <strong>Sẵn sàng cho game</strong>
          <img src={laptopCategoryImg} alt="" loading="lazy" />
          <span>Xem laptop <ArrowRight aria-hidden="true" /></span>
        </Link>
        <Link to="/products?category=linhkien&component=gpu" className="home-promo-rail home-promo-gpu">
          <span>Card đồ họa</span>
          <strong>Nâng cấp hiệu năng</strong>
          <img src={componentCategoryImg} alt="" loading="lazy" />
          <span>Xem GPU <ArrowRight aria-hidden="true" /></span>
        </Link>
      </aside>

      <div className="page-container home-flow">
        {/* Banner chạy qua từng phần thu hút của cửa hàng */}
        <HeroSlider />

        {/* Danh mục sản phẩm */}
        <nav className="home-categories" aria-label="Danh mục mua sắm">
          {STORE_CATEGORIES.map(({ label, image, href }) => (
            <Link key={href} to={href}>
              <img src={image} alt="" width={57} height={57} decoding="async" />
              {label}
            </Link>
          ))}
        </nav>

        {/* Khối thương hiệu nằm ngay dưới danh mục sản phẩm */}
        <section className="home-brands-bar" aria-label="Mua sắm theo thương hiệu">
          <div className="home-brands-inner home-panel">
            <span className="home-brands-label">
              <ShieldCheck aria-hidden="true" className="home-brands-icon" />
              Thương hiệu hàng đầu:
            </span>
            <div className="home-brands-list">
              {PARTNER_BRANDS.map(brand => (
                <Link
                  key={brand}
                  to={`/products?brand=${encodeURIComponent(brand)}`}
                  className="home-brand-item"
                  title={`Xem tất cả sản phẩm từ ${brand}`}
                >
                  {brand}
                </Link>
              ))}
            </div>
          </div>
        </section>

        <div className="home-promo-area">
          <FeaturedDevices liveProducts={allProducts} rankedProducts={bestsellers} />

          <HomePromoBanner deal={weeklyDeals[0]} />

          <section className="home-collection home-collection-laptops" aria-labelledby="home-laptops">
            <SectionHeading id="home-laptops" title="Laptop nổi bật" to="/products?category=laptop" action="Xem tất cả laptop" />
            {loading ? <SkeletonGrid count={4} cols="home-product-grid" /> : laptops.length > 0 ? (
              <div className="home-product-grid">
                {laptops.map(product => <ProductCard key={product.id} p={product} />)}
              </div>
            ) : (
              <p className="home-panel home-empty">
                {loadFailed ? 'Hiện chưa tải được danh mục laptop. Vui lòng thử lại sau.' : 'Chưa có sản phẩm laptop để hiển thị.'}
              </p>
            )}
          </section>
        </div>

        {components.length > 0 && (
          <section className="home-collection home-collection-hardware" aria-labelledby="home-featured-hardware">
            <SectionHeading id="home-featured-hardware" title="Phần cứng nổi bật" to="/products?category=linhkien" action="Xem tất cả linh kiện" />
            <div className="home-product-grid">
              {components.map(product => <ProductCard key={product.id} p={product} />)}
            </div>
          </section>
        )}

        {weeklyDeals.length > 0 && (
          <section aria-labelledby="home-deals">
            <SectionHeading id="home-deals" title="Sản phẩm đang giảm giá" />
            <div className="home-deal-grid">
              {weeklyDeals.map(deal => {
                const originalPrice = Number(deal.original_price || 0)
                const price = Number(deal.price || 0)
                const discount = originalPrice > price ? Math.round((1 - price / originalPrice) * 100) : Number(deal.discount)

                return (
                  <article key={deal.id} className="home-panel home-deal">
                    <Link to={`/products/${deal.id}`} className="home-deal-image" aria-label={deal.name}>
                      <img src={deal.imageUrls?.[0] || deal.image_urls?.[0] || laptopHeroImg} alt="" loading="lazy" />
                      <span>−{discount}%</span>
                    </Link>
                    <div className="home-deal-copy">
                      <h3><Link to={`/products/${deal.id}`}>{deal.name}</Link></h3>
                      <p><strong>{formatPrice(deal.price)}</strong> {originalPrice > price && <del>{formatPrice(originalPrice)}</del>}</p>
                      <button type="button" className="home-cta" onClick={() => {
                        add(deal, 1)
                        addToast(`Đã thêm "${deal.name}" vào giỏ hàng`, 'success')
                      }}>
                        <ShoppingCart aria-hidden="true" /> Thêm vào giỏ
                      </button>
                    </div>
                  </article>
                )
              })}
            </div>
          </section>
        )}

        <section aria-labelledby="home-news">
          <SectionHeading id="home-news" title="Tin công nghệ" to="/news" action="Tất cả bài viết" />
          <div className="home-news-grid">
            {(homeNews.length > 0 ? homeNews : GEARVN_NEWS.slice(0, 4)).map((article, idx) => {
              const thumb = article.thumbnail || article.image || article.imageUrl || laptopHeroImg
              const slug = article.slug || `article-${idx}`
              const href = article.slug ? `/news/${article.slug}` : '/news'
              return (
                <Link key={slug} to={href} className="home-panel home-news">
                  <img
                    src={thumb}
                    alt={article.title || ''}
                    loading="lazy"
                    referrerPolicy="no-referrer"
                    onError={(e) => {
                      if (e.currentTarget.src !== laptopHeroImg) {
                        e.currentTarget.src = laptopHeroImg
                      }
                    }}
                  />
                  <div>
                    <p>{article.categoryLabel || 'Tin Công Nghệ'}</p>
                    <h3>{article.title}</h3>
                  </div>
                </Link>
              )
            })}
          </div>
        </section>

        <section aria-labelledby="home-reviews">
          <SectionHeading id="home-reviews" title="Khách hàng chia sẻ" />
          <div className="home-review-grid">
            {(CUSTOMER_REVIEWS || []).map(review => (
              <figure className="home-panel home-review" key={review.name}>
                <div className="home-stars" aria-label={`${review.rating} trên 5 sao`}>
                  {Array.from({ length: review.rating }, (_, index) => <Star key={index} aria-hidden="true" />)}
                </div>
                <blockquote>{review.comment}</blockquote>
                <figcaption><strong>{review.name}</strong><small>{review.product}</small></figcaption>
              </figure>
            ))}
          </div>
        </section>

        <section aria-label="Dịch vụ mua hàng">
          <ul className="home-services">
            {SERVICE_PILLARS.map(({ icon: Icon, title, sub }) => (
              <li key={title}>
                <Icon aria-hidden="true" />
                <div><strong>{title}</strong><small>{sub}</small></div>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  )
}

function HomePromoBanner({ deal }) {
  const image = deal?.imageUrls?.[0] || deal?.image_urls?.[0] || laptopCategoryImg

  return (
    <Link to={deal ? `/products/${deal.id}` : '/products'} className="home-promo-strip">
      <img src={image} alt="" loading="lazy" />
      <span className="home-promo-strip-copy">
        <strong>{deal ? 'Ưu đãi đang có' : 'Khám phá sản phẩm'}</strong>
        {deal && <span>{deal.name}</span>}
      </span>
      <span className="home-promo-strip-action">
        {deal ? 'Xem ưu đãi' : 'Xem sản phẩm'} <ArrowRight aria-hidden="true" />
      </span>
    </Link>
  )
}

function SectionHeading({ id, title, to, action }) {
  return (
    <div className="home-section-heading">
      <h2 id={id}>{title}</h2>
      {to && <Link to={to}>{action} <ArrowRight aria-hidden="true" /></Link>}
    </div>
  )
}
