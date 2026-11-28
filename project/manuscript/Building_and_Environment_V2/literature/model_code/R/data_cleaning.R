# Analysis dataset construction and validation -----------------------------

analysis_columns <- c(
  "participant_id", "age_years", "pupil_diameter_mm", "m_edi_lux",
  "melanopic_irradiance_mw_m2", "photopic_illuminance_lux",
  "experimental_phase", "sample_number", "pupil_confidence",
  "participant_data_loss", "original_inclusion_status", "included_75",
  "included_50", "m_edi_uncorrected_lux",
  "melanopic_irradiance_uncorrected_mw_m2",
  "photopic_illuminance_uncorrected_lux", "original_file", "sex"
)

make_analysis_dataset <- function(reconstructed = reconstruct_lazar_data()) {
  x <- reconstructed[reconstructed$included_75, ]
  out <- data.frame(
    participant_id = x$id,
    age_years = x$age_years,
    pupil_diameter_mm = x$pupil_diameter_mm,
    m_edi_lux = x$m_edi_lux,
    melanopic_irradiance_mw_m2 = x$melanopic_irradiance_mw_m2,
    photopic_illuminance_lux = x$photopic_illuminance_lux,
    experimental_phase = x$experimental_phase,
    sample_number = x$sample_nr,
    pupil_confidence = x$confidence,
    participant_data_loss = x$participant_data_loss,
    original_inclusion_status = x$excl_time,
    included_75 = x$included_75,
    included_50 = x$included_50,
    m_edi_uncorrected_lux = x$m_edi_uncorrected_lux,
    melanopic_irradiance_uncorrected_mw_m2 =
      x$melanopic_irradiance_uncorrected_mw_m2,
    photopic_illuminance_uncorrected_lux =
      x$photopic_illuminance_uncorrected_lux,
    original_file = x$`Original file`,
    sex = x$sex,
    stringsAsFactors = FALSE
  )
  out[order(out$participant_id, out$sample_number), analysis_columns]
}

primary_field_data <- function(data, loss_threshold = c("75", "50"),
                               confidence_threshold = 0.6,
                               light_variable = "m_edi_lux") {
  loss_threshold <- match.arg(loss_threshold)
  keep_cohort <- if (loss_threshold == "75") data$included_75 else data$included_50
  keep <- keep_cohort & data$experimental_phase == "Field" &
    data$pupil_confidence >= confidence_threshold &
    is.finite(data$pupil_diameter_mm) & is.finite(data$age_years) &
    is.finite(data[[light_variable]]) & data[[light_variable]] > 0
  data[which(keep), , drop = FALSE]
}

summarise_participant_light_bins <- function(data,
                                             breaks = c(1, 10, 100, 1000, 10000, Inf),
                                             light_variable = "m_edi_lux") {
  if (any(diff(breaks) <= 0)) stop("Light-bin breaks must be strictly increasing")
  bins <- cut(data[[light_variable]], breaks = breaks, right = FALSE,
              include.lowest = TRUE)
  key <- interaction(data$participant_id, bins, drop = TRUE)
  split_rows <- split(seq_len(nrow(data)), key)
  rows <- lapply(split_rows, function(idx) {
    data.frame(
      participant_id = data$participant_id[idx[1]],
      age_years = unique(data$age_years[idx])[1],
      light_bin = as.character(bins[idx[1]]),
      m_edi_lux = stats::median(data[[light_variable]][idx]),
      pupil_diameter_mm = stats::median(data$pupil_diameter_mm[idx]),
      photopic_illuminance_lux = stats::median(data$photopic_illuminance_lux[idx]),
      n_observations = length(idx),
      stringsAsFactors = FALSE
    )
  })
  out <- do.call(rbind, rows)
  rownames(out) <- NULL
  n_bins <- table(out$participant_id)
  out$participant_weight <- 1 / as.numeric(n_bins[out$participant_id])
  out
}

validate_analysis_data <- function(data) {
  ages_per_id <- tapply(data$age_years, data$participant_id,
                        function(x) length(unique(x[!is.na(x)])))
  duplicate_key <- duplicated(data[c("participant_id", "sample_number")])
  ordering_bad <- vapply(split(data$sample_number, data$participant_id),
                         function(x) any(diff(x) < 0), logical(1))
  data.frame(
    check = c(
      "participants_75", "participants_50", "observations_all_75",
      "field_complete_observations", "age_min", "age_max", "pupil_min",
      "pupil_max", "m_edi_min", "m_edi_max", "duplicate_participant_sample",
      "participants_with_inconsistent_age", "participants_out_of_order",
      "unknown_phase_labels"
    ),
    value = c(
      length(unique(data$participant_id[data$included_75])),
      length(unique(data$participant_id[data$included_50])),
      nrow(data),
      nrow(primary_field_data(data)),
      min(data$age_years, na.rm = TRUE), max(data$age_years, na.rm = TRUE),
      min(data$pupil_diameter_mm, na.rm = TRUE),
      max(data$pupil_diameter_mm, na.rm = TRUE),
      min(data$m_edi_lux, na.rm = TRUE), max(data$m_edi_lux, na.rm = TRUE),
      sum(duplicate_key), sum(ages_per_id != 1), sum(ordering_bad),
      sum(!is.na(data$experimental_phase) &
            !data$experimental_phase %in% c("Dark", "Lab", "Field"))
    ),
    stringsAsFactors = FALSE
  )
}

