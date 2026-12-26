# JSON-LD 结构化数据处方（W3C JSON-LD 1.1 + schema.org）

> 所有 `YOUR_` 前缀字段均为**必须替换的占位符**，报告里显式标注，绝不编造真实企业名、价格、评价、作者或资质。
> 处方遵循一条铁律：**只标记页面可见的真实内容**；Schema 与可见正文冲突时，先修页面，再补标记。

## 页面类型判定

| 页面特征 | 推荐主类型 | 配套类型 |
|---|---|---|
| 首页 / 企业官网 | `Organization` + `WebSite` | `BreadcrumbList` |
| 产品页 | `Product` | `BreadcrumbList`、`Offer` |
| 服务页 | `Service` | `Organization`、`AreaService` |
| 文章 / 博客 / 指南 | `Article` 或 `BlogPosting` | `Person`（author）、`BreadcrumbList` |
| 问答页 | `FAQPage` | `WebPage` |
| 步骤教程页 | `HowTo` | `BreadcrumbList` |
| 本地服务页 | `LocalBusiness` | `PostalAddress`、`GeoCoordinates` |

## 1. 首页 / 企业页

```json
{
  "@context": "https://schema.org",
  "@type": "Organization",
  "name": "YOUR_ORGANIZATION_FULL_NAME",
  "url": "YOUR_CANONICAL_HOMEPAGE_URL",
  "logo": "YOUR_LOGO_ABSOLUTE_HTTPS_URL",
  "description": "YOUR_ONE_SENTENCE_DESCRIPTION_VISIBLE_ON_PAGE",
  "sameAs": ["YOUR_OFFICIAL_SOCIAL_PROFILE_URL_1", "YOUR_OFFICIAL_SOCIAL_PROFILE_URL_2"],
  "address": {
    "@type": "PostalAddress",
    "streetAddress": "YOUR_STREET_ADDRESS",
    "addressLocality": "YOUR_CITY",
    "addressRegion": "YOUR_PROVINCE",
    "addressCountry": "CN"
  },
  "telephone": "YOUR_PUBLIC_PHONE_NUMBER"
}
```

国内站点务必补工商全称、`address`（含行政区划）与统一对外电话；多语言站点补 `alternateName`。

## 2. 网站与站内搜索

```json
{
  "@context": "https://schema.org",
  "@type": "WebSite",
  "name": "YOUR_SITE_NAME",
  "url": "YOUR_CANONICAL_HOMEPAGE_URL",
  "inLanguage": "zh-CN",
  "publisher": { "@type": "Organization", "name": "YOUR_ORGANIZATION_FULL_NAME" }
}
```

## 3. 文章 / 指南页

```json
{
  "@context": "https://schema.org",
  "@type": "Article",
  "headline": "YOUR_EXACT_VISIBLE_H1",
  "description": "YOUR_VISIBLE_META_DESCRIPTION",
  "image": "YOUR_ARTICLE_HERO_IMAGE_ABSOLUTE_URL",
  "datePublished": "YYYY-MM-DD",
  "dateModified": "YYYY-MM-DD",
  "author": {
    "@type": "Person",
    "name": "YOUR_REAL_AUTHOR_NAME",
    "url": "YOUR_AUTHOR_PROFILE_URL"
  },
  "publisher": { "@type": "Organization", "name": "YOUR_ORGANIZATION_FULL_NAME" },
  "mainEntityOfPage": "YOUR_CANONICAL_ARTICLE_URL"
}
```

`datePublished` / `dateModified` 必须与页面可见日期一致，不能虚构作者。

## 4. 产品 / 服务页

```json
{
  "@context": "https://schema.org",
  "@type": "Product",
  "name": "YOUR_EXACT_VISIBLE_PRODUCT_NAME",
  "description": "YOUR_VISIBLE_PRODUCT_DESCRIPTION",
  "image": "YOUR_PRODUCT_IMAGE_ABSOLUTE_URL",
  "brand": { "@type": "Brand", "name": "YOUR_BRAND_NAME" },
  "offers": {
    "@type": "Offer",
    "price": "YOUR_VISIBLE_PRICE_OR_OMIT_IF_NOT_PUBLIC",
    "priceCurrency": "CNY",
    "availability": "https://schema.org/InStock",
    "url": "YOUR_CANONICAL_PRODUCT_URL"
  }
}
```

无公开价格时不要编造 `price`；可改用 `Service` 并在正文写明计费方式与咨询入口。

## 5. FAQ 页（AEO 高频）

```json
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "YOUR_REAL_USER_QUESTION_1",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "YOUR_VISIBLE_CONCISE_ANSWER_1"
      }
    }
  ]
}
```

问题用用户真实问法，答案与页面可见文本逐字一致；不给隐藏内容或广告问答加标记。

## 6. 本地服务页

```json
{
  "@context": "https://schema.org",
  "@type": "LocalBusiness",
  "name": "YOUR_EXACT_VISIBLE_LOCAL_BUSINESS_NAME",
  "url": "YOUR_CANONICAL_PAGE_URL",
  "telephone": "YOUR_PUBLIC_PHONE_NUMBER",
  "address": {
    "@type": "PostalAddress",
    "streetAddress": "YOUR_STREET_ADDRESS",
    "addressLocality": "YOUR_CITY",
    "addressRegion": "YOUR_PROVINCE",
    "postalCode": "YOUR_POSTAL_CODE",
    "addressCountry": "CN"
  },
  "areaServed": { "@type": "AdministrativeArea", "name": "YOUR_SERVICE_CITY" },
  "openingHoursSpecification": {
    "@type": "OpeningHoursSpecification",
    "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
    "opens": "09:00",
    "closes": "18:00"
  }
}
```

`areaServed` 写清服务区域与响应时效，优于把地域词堆进 Title。

## 校验清单

- [ ] `<script type="application/ld+json">` 可被 `json.loads` 解析
- [ ] `@context` 为 `https://schema.org`，`@type` 为 schema.org 合法类型
- [ ] 无 `YOUR_` / `TODO` / `示例` 等占位符残留
- [ ] 每个字段都能在页面可见内容中找到对应事实
- [ ] 多类型用 `@graph` 组织，避免多个互不关联的孤立实体
