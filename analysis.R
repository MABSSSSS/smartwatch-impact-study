# analysis.R - Did smartwatches hurt all traditional watches, or mainly cheaper ones?
# Reads : watches.csv
# Writes: summary_market.csv, summary_price_tiers.csv, whatif.csv and fig1-fig4 (.png)
# Run   : Rscript analysis.R   (from this folder)

library(ggplot2)

watches <- read.csv("watches.csv")

# One fixed colour per watch type, used in every chart
colours <- c(Quartz = "#257de0", Mechanical = "#f47230", Digital = "#00b894", Smartwatch = "#6a4ce2")
measure_colours <- c(Units = "#84b9f3", Value = "#1757ac")

# ---- 1. Helpers ---------------------------------------------------------------

pct <- function(before, after) (after / before - 1) * 100

# Save a table with its numbers rounded (charts use the unrounded numbers)
save_table <- function(table, file, digits) {
  numbers <- sapply(table, is.numeric)
  table[numbers] <- round(table[numbers], digits)
  write.csv(table, file, row.names = FALSE)
  print(table)
}

# Percentage change in units and value between two years, for each segment
change_table <- function(name, from, to) {
  d <- subset(watches, dataset == name)
  a <- subset(d, year == from)
  b <- subset(d, year == to)
  b <- b[match(a$segment, b$segment), ]          # same segment order in both years
  data.frame(segment = a$segment, from_year = from, to_year = to,
             units_from_m = a$units_million, units_to_m = b$units_million,
             units_change_pct = pct(a$units_million, b$units_million),
             value_from_m = a$value_million, value_to_m = b$value_million,
             value_change_pct = pct(a$value_million, b$value_million),
             currency = a$currency)
}

# Shared look for every chart
look <- theme_minimal(base_size = 13) +
  theme(plot.title = element_text(face = "bold", size = 17, colour = "#191919"),
        plot.subtitle = element_text(colour = "#666666", margin = margin(b = 12)),
        plot.caption = element_text(colour = "#666666", hjust = 0, size = 9.5, margin = margin(t = 12)),
        plot.title.position = "plot", plot.caption.position = "plot",
        panel.grid.minor = element_blank(), panel.grid.major.x = element_blank(),
        panel.grid.major.y = element_line(colour = "#e6e6e6", linewidth = 0.3),
        legend.position = "top", legend.justification = "left", legend.title = element_blank(),
        plot.margin = margin(16, 20, 12, 16))

save_chart <- function(file, chart) ggsave(file, chart, width = 10, height = 6.2, dpi = 300, bg = "white")

# ---- 2. Percentage changes ----------------------------------------------------

market <- change_table("world_trade", 2014, 2025)
tiers  <- change_table("swiss_price", 2015, 2025)
save_table(market, "summary_market.csv", 3)
save_table(tiers, "summary_price_tiers.csv", 3)

# ---- 3. "What if smartwatches never arrived?" ---------------------------------
# Fit a straight line to Swiss quartz exports up to 2014, then extend it to 2025.
# The answer depends on the first year used, so we try every start year 2000-2010
# and keep the lowest and highest projection. That range is the shaded band.
# Mechanical watches are left out: their pre-2015 boom would give a silly projection.

quartz <- subset(watches, dataset == "swiss_trade" & segment == "electronic")
quartz <- quartz[order(quartz$year), ]
future <- data.frame(year = 2015:2025)

projections <- sapply(2000:2010, function(start) {
  model <- lm(units_million ~ year, data = subset(quartz, year >= start & year <= 2014))
  predict(model, future)
})                                               # one column per start year

whatif <- data.frame(year = future$year,
                     actual = quartz$units_million[match(future$year, quartz$year)],
                     trend_low = apply(projections, 1, min),
                     trend_high = apply(projections, 1, max))
whatif$gap_small_pct <- pct(whatif$trend_low, whatif$actual)    # gap to the lowest trend
whatif$gap_large_pct <- pct(whatif$trend_high, whatif$actual)   # gap to the highest trend
save_table(whatif, "whatif.csv", 2)

# ---- 4. Charts ----------------------------------------------------------------

# Chart 1: traditional units against smartwatch shipments. Missing years stay blank.
units <- subset(watches, dataset %in% c("world_trade", "smartwatch"))
units$type <- c(quartz = "Quartz", mechanical = "Mechanical", "digital display" = "Digital",
                IDC = "Smartwatch", "Strategy Analytics" = "Smartwatch")[units$segment]
units$type <- factor(units$type, names(colours))

fig1 <- ggplot(units, aes(year, units_million, colour = type, group = segment)) +
  annotate("rect", xmin = 2014.5, xmax = 2020.5, ymin = 0, ymax = 950, fill = "#f3f3f3") +
  annotate("text", x = 2017.5, y = 900, label = "No reliable quartz count\n(China's units missing)",
           size = 3.6, colour = "#666666") +
  geom_line(linewidth = 0.9, na.rm = TRUE) +
  geom_point(size = 2.4, na.rm = TRUE) +
  annotate("text", x = 2016.2, y = 145, label = "2018: smartwatch\nsource changes, 45M\nto a wider 75M count",
           size = 3.4, colour = "#666666") +
  annotate("segment", x = 2017.3, xend = 2017.88, y = 105, yend = 80, colour = "#999999", linewidth = 0.3) +
  scale_colour_manual(values = colours) +
  scale_x_continuous(breaks = seq(2010, 2025, 3)) +
  labs(title = "Quartz watches shrank while smartwatches grew",
       subtitle = "Millions of watches per year, all brands. Traditional = exports; smartwatch = estimated shipments",
       x = NULL, y = NULL,
       caption = paste("Hong Kong re-exports count some watches twice. 'Digital' (HS 9102.12) may include some smartwatches.",
                       "2024 smartwatches: forecast.\nSources: UN Comtrade (39 exporters), Strategy Analytics, IDC.",
                       "Timing is consistent with displacement; it is not proof.")) + look

# Charts 2 and 3 have the same shape: units change beside value change
change_chart <- function(table, title, subtitle, caption) {
  long <- rbind(data.frame(segment = table$segment, measure = "Units", change = table$units_change_pct),
                data.frame(segment = table$segment, measure = "Value", change = table$value_change_pct))
  long$segment <- factor(long$segment, unique(table$segment))
  ggplot(long, aes(segment, change, fill = measure)) +
    geom_col(position = position_dodge(0.5), width = 0.44) +
    geom_hline(yintercept = 0, colour = "#666666", linewidth = 0.4) +
    geom_text(aes(label = sprintf("%+.0f%%", change), vjust = ifelse(change < 0, 1.5, -0.6)),
              position = position_dodge(0.5), size = 4, colour = "#191919") +
    scale_fill_manual(values = measure_colours) +
    scale_y_continuous(labels = function(x) paste0(x, "%"), expand = expansion(mult = 0.12)) +
    labs(title = title, subtitle = subtitle, x = NULL, y = NULL, caption = caption) + look
}

market_plot <- market[match(c("quartz", "digital display", "mechanical"), market$segment), ]
market_plot$segment <- c("Quartz", "Digital", "Mechanical")
fig2 <- change_chart(market_plot, "Fewer mechanical watches, but worth far more",
  "World exports, change from 2014 to 2025, all brands",
  paste("Value in US dollars, not adjusted for inflation. Hong Kong re-exports count some watches twice.",
        "\n'Digital' (HS 9102.12) may include some smartwatches. Source: UN Comtrade (39 exporters)."))

tiers_plot <- tiers
tiers_plot$segment <- sub("over", "Over", sub("under", "Under", sub("3000", "3,000", tiers$segment)))
fig3 <- change_chart(tiers_plot, "Below CHF 3,000 every price level fell; only the top grew",
  "Swiss watch exports by export price, change from 2015 to 2025",
  paste("Export prices, not shop prices. Value in Swiss francs, not adjusted for inflation.",
        "\nSource: Federation of the Swiss Watch Industry FH."))

# Chart 4: the what-if band against what really happened
gap <- function(y) with(whatif[whatif$year == y, ],
  sprintf("%d: %.0f-%.0f%% below trend", y, -max(gap_small_pct, gap_large_pct), -min(gap_small_pct, gap_large_pct)))
marks <- subset(quartz, year %in% c(2019, 2025))
fig4 <- ggplot() +
  geom_ribbon(data = whatif, aes(year, ymin = trend_low, ymax = trend_high), fill = "#b9b9b9", alpha = 0.45) +
  geom_line(data = quartz, aes(year, units_million), colour = colours["Quartz"], linewidth = 1) +
  geom_point(data = marks, aes(year, units_million), colour = colours["Quartz"], size = 3) +
  geom_vline(xintercept = 2015, linetype = "dashed", colour = "#666666", linewidth = 0.4) +
  annotate("text", x = 2014.8, y = 3, hjust = 1, label = "Apple Watch launches, 2015", size = 3.6, colour = "#666666") +
  annotate("text", x = 2019.25, y = 14.2, hjust = 0, label = gap(2019), size = 4, fontface = "bold") +
  annotate("text", x = 2025, y = 7.4, hjust = 1, label = gap(2025), size = 4, fontface = "bold") +
  annotate("text", x = 2020.3, y = max(whatif$trend_high) + 1.2, label = "If the old trend had continued", size = 3.8, colour = "#666666") +
  scale_y_continuous(limits = c(0, NA)) +
  labs(title = "What if smartwatches never arrived?",
       subtitle = "Swiss quartz watch exports, millions per year, against their pre-2015 trend", x = NULL, y = NULL,
       caption = paste("Band = lowest to highest straight-line trend using start years 2000 to 2010. It is not a confidence interval.",
                       "\n2019 is the main benchmark: later years also reflect COVID-19 and US tariffs. Source: UN Comtrade.",
                       "Consistent with displacement; not proof.")) + look

save_chart("fig1_substitution.png", fig1)
save_chart("fig2_value_vs_volume.png", fig2)
save_chart("fig3_price_tiers.png", fig3)
save_chart("fig4_what_if.png", fig4)

